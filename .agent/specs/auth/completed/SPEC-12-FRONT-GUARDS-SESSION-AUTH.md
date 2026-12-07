# Spec 12 — Rotas, Guardas e Inicialização da Sessão

| Campo        | Valor                                                     |
|--------------|-----------------------------------------------------------|
| Status       | Concluída (2026-09-25) — revisão 1; rewrite da Vercel pendente |
| Camada       | Frontend (Vue 3 + Vue Router)                             |
| Dependências | Specs 06 (refresh), 09 (sessão), 10 (login), 11 (cadastro), UI-01 |
| Bloqueia     | Todas as telas protegidas (`inventory` e seguintes)       |
| Referência   | RFC — Seção 7.1 (Silent Refresh no F5); checklist do frontend (guardas por `role`) |

> **Revisão 2 (2026-10-01) — [Spec 15](./SPEC-15-FRONT-PASSWORD-CHANGE-AUTH.md):** nova rota `change-password` (`/nova-senha`, `guestOnly`, com `beforeEnter` que exige etapa válida).

> **Revisão 1 (2026-09-25) — implementação:** (1) **`watch` da guarda só reage a `authenticated → anonymous`.** O código da §7 também reagia ao primeiro refresh (`unknown → anonymous`, e `unknown → anonymous → unknown` sem rede). Nesse momento a rota atual ainda é a inicial do Vue Router, sem `matched`, e parece protegida: um F5 em `/cadastro` sem sessão ia para o login, e o aviso de sem conexão não aparecia (casos 09 e 17). (2) O `watch` usa a mesma regra da guarda para a `home`: login **sem** `redirect` (`loginFor`). (3) **"Tentar novamente"** (`App.vue`): `router.replace({ path, query, hash, force: true })`. Sem `force`, navegar para a rota atual é ignorado e a guarda não roda: um retry que termina sem sessão deixaria o usuário numa tela protegida. O aviso continua na tela, com o botão carregando (prop `retrying` do `SessionOfflineNotice`), até o retry decidir o destino; sem isso a tela ficava em branco entre o clique e a resposta. (4) `router.ts` exporta o router como `default`, deixa de descobrir rotas por `import.meta.glob` e mantém `createWebHistory(import.meta.env.BASE_URL)`. (5) As §9.2 e §9.3 já tinham sido implementadas nas Specs 10 e 11. (6) A `SessionPreviewView` mostra o papel em PT-BR (Administrador, Estoquista, Cozinheiro). (7) Testes além da §11: `router.test.ts` (rota desconhecida), `App.test.ts` (carregamento, sem conexão, retry com e sem sessão). (8) O teste de ponta a ponta revelou um bug de validação nos formulários de login e cadastro, corrigido em commit separado (Specs 10 e 11, Revisão 3). (9) O `vercel.json` continua nas pendências do README (§9).

---

## 1. Objetivo

Fechar o fluxo de autenticação no frontend:

1. **Restaurar a sessão ao abrir ou recarregar a página (F5)**, chamando `/auth/refresh` antes de decidir para onde o usuário vai.
2. **Proteger as rotas**: quem não está logado vai para o login; quem está logado não vê login nem cadastro; quem não tem o papel exigido vê "acesso negado".
3. **Reagir à sessão que cai** a qualquer momento (refresh falhou, logout em outra aba).
4. Títulos de página, anúncio de navegação para leitores de tela e tela de carregamento inicial.

Com esta spec, o fluxo completo funciona de ponta a ponta: cadastro → login → F5 → continua logado → logout.

## 2. Escopo

**Dentro do escopo**
- Rotas da feature `auth` e a composição no `router.ts`.
- Tipagem do `meta` das rotas.
- Guarda global de autenticação e papéis.
- Inicialização da sessão (`bootstrap`) na store.
- Telas de carregamento, sem conexão e acesso negado.
- Tela provisória de sessão para a rota `home`.
- Ajustes pendentes nas Specs 09, 10 e 11.

**Fora do escopo**
- Página 404 (rotas desconhecidas vão para `home`, e a guarda decide o resto).
- Menu, cabeçalho e layout do painel logado (spec do `inventory`).
- Testes ponta a ponta no navegador (recomendados na Spec 10, seção 11).

---

## 3. Estrutura de arquivos

```
frontend/src/
├── App.vue                                # ALTERAR — carregamento, sem conexão, anúncio de rota
├── main.ts                                # ALTERAR — simplifica onSessionExpired (seção 9.1)
├── router.ts                              # ALTERAR — cria o router e compõe as rotas das features
└── features/
    └── auth/
        ├── components/
        │   ├── SessionOfflineNotice.vue   # CRIAR
        │   └── SessionSplash.vue          # CRIAR
        ├── route.ts                       # ALTERAR — rotas da feature e guarda de autenticação
        ├── store.ts                       # ALTERAR — bootstrap() e bootstrapError
        └── views/
            ├── ForbiddenView.vue          # CRIAR
            └── SessionPreviewView.vue     # CRIAR — PROVISÓRIA, até existir a home do inventory
```

`route.ts` continua arquivo único: contém as rotas da feature e a guarda, que são a mesma responsabilidade (quem pode entrar em qual rota).

---

## 4. Metadados das rotas

```ts
// router.ts
import 'vue-router'

import type { Role } from '@/features/auth/types'

declare module 'vue-router' {
  interface RouteMeta {
    /** Rota acessível sem login. */
    public?: boolean
    /** Rota só para quem NÃO está logado (login, cadastro). Implica public. */
    guestOnly?: boolean
    /** Papéis permitidos. Ausente = qualquer usuário logado. */
    roles?: Role[]
    /** Título da aba do navegador. */
    title?: string
  }
}
```

**Protegida por padrão.** Uma rota sem `meta` exige login. Só é pública a rota que declara `public: true` ou `guestOnly: true`.

O contrário (pública por padrão, protegida com `requiresAuth: true`) faria com que uma rota nova esquecida sem `meta` ficasse aberta para qualquer pessoa. Com a regra adotada, esquecer o `meta` no máximo pede login onde não precisava, o que aparece logo no primeiro teste.

> A Spec 09 (seção 8) usava `meta.requiresAuth`. Esta spec substitui essa convenção; o ajuste está na seção 9.1.

**Herança:** a guarda lê o `meta` de todas as rotas do caminho (`to.matched`). Um `roles` declarado numa rota pai vale para todas as filhas. Isso permite proteger um módulo inteiro (ex.: `/relatorios/*` só para `admin`) em um lugar só.

---

## 5. Rotas — `features/auth/route.ts`

```ts
import type { RouteRecordRaw } from 'vue-router'

export const authRoutes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'login',
    component: () => import('./views/LoginView.vue'),
    meta: { guestOnly: true, title: 'Entrar' },
  },
  {
    path: '/cadastro',
    name: 'register',
    component: () => import('./views/RegisterView.vue'),
    meta: { guestOnly: true, title: 'Cadastro' },
  },
  {
    path: '/acesso-negado',
    name: 'forbidden',
    component: () => import('./views/ForbiddenView.vue'),
    meta: { title: 'Acesso negado' },
  },
]
```

- **Carregamento sob demanda** (`() => import(...)`): cada tela vira um arquivo separado no build. Quem abre o login não baixa o código do cadastro, e vice-versa.
- Os caminhos ficam em português (`/cadastro`, `/acesso-negado`), porque aparecem na barra de endereço do usuário. Os **nomes** das rotas (`register`, `forbidden`) ficam em inglês, porque só aparecem no código.
- O `redirectSchema` da Spec 10 já recusa `/login` e `/cadastro` como destino de volta.

### 5.1. Composição — `router.ts`

```ts
import { createRouter, createWebHistory } from 'vue-router'

import { authRoutes } from '@/features/auth/route'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    ...authRoutes,
    {
      path: '/',
      name: 'home',
      // PROVISÓRIO: trocar pela tela inicial do inventory quando ela existir.
      component: () => import('@/features/auth/views/SessionPreviewView.vue'),
      meta: { title: 'Início' },
    },
    { path: '/:pathMatch(.*)*', redirect: { name: 'home' } },
  ],
  scrollBehavior: (_to, _from, saved) => saved ?? { top: 0 },
})

export default router
```

- **A guarda não é instalada aqui**, e sim no `main.ts`, depois do Pinia (seção 9.1). O `router.ts` é importado antes de o Pinia existir, e a guarda usa a store: instalada neste arquivo, ela quebraria com o erro "getActivePinia was called with no active Pinia".
- **`router.ts` é o ponto de composição:** importa as rotas de cada feature. É o único lugar, além do `main.ts` e do `App.vue`, que conhece várias features ao mesmo tempo.
- **Rota desconhecida vai para `home`**, e a guarda decide o resto (login, se não houver sessão).
- **Deploy na Vercel:** com `createWebHistory`, um F5 em `/cadastro` pede esse caminho ao servidor. O `vercel.json` precisa de um *rewrite* de todas as rotas para `/index.html`, senão a Vercel responde 404. Se já existir para outras rotas, nada muda.

---

## 6. Inicialização da sessão — `store.ts`

Complemento da store da Spec 09.

```ts
const bootstrapError = ref<'offline' | null>(null)
let bootstrapInFlight: Promise<void> | null = null

/**
 * Descobre se há sessão, uma única vez por carregamento da página.
 * Chamada pela guarda antes de toda navegação; só faz algo enquanto status = 'unknown'.
 */
function bootstrap(): Promise<void> {
  if (status.value !== 'unknown') return Promise.resolve()

  bootstrapInFlight ??= (async () => {
    bootstrapError.value = null
    try {
      await refresh()
    } catch (error) {
      if (toApiError(error).code === 'NETWORK_ERROR') {
        status.value = 'unknown'
        bootstrapError.value = 'offline'
      }
      // Outros erros (401 SESSION_INVALID etc.): refresh() já chamou clearSession()
      // e o status ficou 'anonymous'.
    } finally {
      bootstrapInFlight = null
    }
  })()

  return bootstrapInFlight
}
```

`bootstrap` e `bootstrapError` passam a fazer parte do retorno da store.

| Resultado do refresh | `status` | `bootstrapError` | O que a tela mostra |
|----------------------|----------|------------------|---------------------|
| `200` | `authenticated` | `null` | A rota pedida |
| `401 SESSION_INVALID` (sem cookie, expirado, revogado) | `anonymous` | `null` | Login (se a rota for protegida) |
| Erro de rede | `unknown` | `offline` | Aviso de sem conexão, com botão "Tentar novamente" |
| `5xx` ou resposta fora do contrato | `anonymous` | `null` | Login |

**Por que o erro de rede não leva ao login:** a sessão pode estar perfeitamente válida; só a internet caiu. Mandar para o login faria o usuário digitar a senha à toa, e o login também falharia sem conexão. Com o aviso, ele tenta de novo quando a rede voltar, e continua logado.

**Uma única chamada:** a guarda chama `bootstrap()` antes de toda navegação, mas o refresh só acontece enquanto o `status` é `unknown`. Chamadas simultâneas recebem a mesma promessa (`bootstrapInFlight`).

**Custo aceito:** toda visita ao login sem sessão faz uma chamada a `/auth/refresh` que responde `401`. Daria para evitar com um cookie auxiliar legível pelo JavaScript indicando "há sessão", mas isso acrescenta um estado a manter sincronizado. Não adotado no MVP.

---

## 7. Guarda — `installAuthGuard`

```ts
import { watch } from 'vue'
import type { RouteLocationNormalized, Router } from 'vue-router'

import { parseRedirect } from './schemas/redirect.schema'
import { useAuthStore } from './store'

function isPublic(to: RouteLocationNormalized): boolean {
  return to.matched.some((r) => r.meta.public || r.meta.guestOnly)
}

function isGuestOnly(to: RouteLocationNormalized): boolean {
  return to.matched.some((r) => r.meta.guestOnly)
}

function requiredRoles(to: RouteLocationNormalized) {
  return to.matched.flatMap((r) => r.meta.roles ?? [])
}

export function installAuthGuard(router: Router): void {
  router.beforeEach(async (to) => {
    const auth = useAuthStore()
    await auth.bootstrap()

    // Sem conexão: o App.vue mostra o aviso; a navegação segue sem decidir nada.
    if (auth.bootstrapError === 'offline') return true

    if (isGuestOnly(to) && auth.isAuthenticated) {
      return parseRedirect(to.query.redirect) ?? { name: 'home' }
    }

    if (!isPublic(to) && !auth.isAuthenticated) {
      return to.name === 'home'
        ? { name: 'login' }
        : { name: 'login', query: { redirect: to.fullPath } }
    }

    const roles = requiredRoles(to)
    if (roles.length > 0 && !auth.hasRole(...roles)) {
      return { name: 'forbidden', replace: true }
    }

    return true
  })

  router.afterEach((to) => {
    const title = [...to.matched].reverse().find((r) => r.meta.title)?.meta.title
    document.title = title ? `${title} | RistoApp` : 'RistoApp'
  })

  // Sessão que cai depois da navegação (refresh falhou, logout em outra aba).
  const auth = useAuthStore()
  watch(
    () => auth.status,
    (status) => {
      const current = router.currentRoute.value
      if (status === 'anonymous' && !isPublic(current)) {
        router.replace({ name: 'login', query: { redirect: current.fullPath } })
      }
    },
  )
}
```

**Regras:**

| Situação | Resultado |
|----------|-----------|
| Rota protegida, sem sessão | Login, com `redirect` para voltar depois |
| Rota `home`, sem sessão | Login, **sem** `redirect` (voltar para `/` já é o padrão) |
| Login ou cadastro, com sessão | Destino do `redirect` validado, ou `home` |
| Rota com `roles`, papel não permitido | "Acesso negado" |
| Sessão cai numa rota protegida | Login, com `redirect` para a rota atual |
| Sessão cai numa rota pública | Nada muda |

- **Guardas retornam o destino** (`return { name: 'login' }`), sem usar o terceiro parâmetro `next()`. É a forma recomendada desde o Vue Router 4 e a única que o projeto deve usar.
- **A guarda de papéis é conveniência, não segurança.** Ela evita mostrar telas que o usuário não pode usar, mas quem garante a permissão é o backend (`require_roles`, Spec 08). Um usuário que altere o JavaScript no navegador verá a tela, mas cada chamada à API voltará `403`.
- O `redirect` é sempre lido com `parseRedirect` (Spec 10, seção 4.2), nunca direto da URL.

---

## 8. Telas

### 8.1. `App.vue`

```vue
<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import SessionOfflineNotice from '@/features/auth/components/SessionOfflineNotice.vue'
import SessionSplash from '@/features/auth/components/SessionSplash.vue'
import { useAuthStore } from '@/features/auth/store'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()
const announcement = ref('')

router.afterEach(() => {
  announcement.value = ''
  requestAnimationFrame(() => (announcement.value = document.title))
})

async function retry() {
  await auth.bootstrap()
  if (!auth.bootstrapError) await router.replace(route.fullPath)
}
</script>

<template>
  <SessionOfflineNotice v-if="auth.bootstrapError === 'offline'" @retry="retry" />
  <SessionSplash v-else-if="auth.status === 'unknown'" />
  <RouterView v-else />

  <p class="sr-only" aria-live="polite">{{ announcement }}</p>
</template>
```

**Anúncio de navegação:** numa aplicação de página única, trocar de tela não recarrega a página, e o leitor de tela não percebe a mudança. A região `aria-live` anuncia o título da nova página ("Entrar | RistoApp") a cada navegação.

### 8.2. `SessionSplash.vue`

Mostrada enquanto o refresh inicial não termina (normalmente menos de meio segundo).

- `BrandLogo` e `BaseSpinner` centralizados, sobre o fundo `background`.
- **Aparece só após 150 ms.** Se o refresh terminar antes, a tela não pisca. Implementado com um `setTimeout` que liga a visibilidade.
- `BaseSpinner` com `label="Verificando sua sessão"`.

### 8.3. `SessionOfflineNotice.vue`

- `BaseAlert tone="neutral"` com o título "Sem conexão com o servidor" e o texto "Verifique sua internet. Sua sessão continua salva neste dispositivo."
- `BaseButton` "Tentar novamente", que emite `retry`. Mostra `loading` enquanto tenta.
- **Tenta sozinho quando a conexão volta:** escuta o evento `online` do navegador (`useEventListener(window, 'online', ...)`, do `@vueuse/core`, já instalado) e emite `retry`.

### 8.4. `ForbiddenView.vue`

- Título "Acesso negado", texto "Seu perfil não tem permissão para acessar esta página. Se precisar desse acesso, fale com o administrador do restaurante."
- `BaseButton` "Voltar ao início" (rota `home`).
- Rota protegida, sem `roles`: qualquer usuário logado pode vê-la.

### 8.5. `SessionPreviewView.vue` (provisória)

Serve de `home` até existir a tela inicial do `inventory`, e permite validar o fluxo inteiro agora.

- Mostra `user.name`, `company.trade_name` e o papel em um `BaseCard`.
- Botão "Sair", que chama `auth.logout()`. A navegação para o login é feita pelo `watch` da guarda (seção 7), sem código na tela.
- **Remover quando a rota `home` apontar para o `inventory`.** Um comentário `// PROVISÓRIO` marca o import no `router.ts`.

---

## 9. Ajustes em specs anteriores

### 9.1. Spec 09 — `main.ts`

Duas mudanças: o `onSessionExpired` só limpa a sessão (a navegação para o login agora é feita pelo `watch` da guarda, que cobre também o logout em outra aba), e a guarda é instalada **depois** do Pinia e **antes** do `app.use(router)`:

```ts
const app = createApp(App)
const pinia = createPinia()

app.use(pinia)
app.use(VueQueryPlugin, { queryClient })

const auth = useAuthStore(pinia)

configureSession({
  getAccessToken: () => auth.accessToken,
  refreshSession: () => auth.refresh(),
  onSessionExpired: () => auth.clearSession(),
})

installAuthGuard(router)   // precisa do Pinia ativo e deve vir antes da primeira navegação
app.use(router)
app.mount('#app')
```

A ordem importa: `app.use(router)` dispara a primeira navegação, e ela precisa encontrar a guarda já instalada e o cliente HTTP já configurado.

O `meta.requiresAuth` citado na Spec 09 deixa de existir (seção 4).

### 9.2. Spec 10 — e-mail preenchido vindo do cadastro

A Spec 11 (seção 6) previa levar o e-mail ao login pela URL (`/login?email=...`). **Esta spec muda o mecanismo para o estado do histórico do navegador:**

```ts
// RegisterForm, no link "Fazer login" do erro EMAIL_ALREADY_REGISTERED
router.push({ name: 'login', state: { email: values.email } })
```

**Motivo:** um e-mail na URL fica no histórico do navegador, pode ser copiado junto com o link e aparece nos logs de acesso da Vercel. O estado do histórico (`history.state`) não sai do navegador.

Na tela de login, o valor é lido e validado com zod antes de preencher o campo:

```ts
// schemas/login.schema.ts — complemento
export const loginPrefillSchema = z.object({
  email: z.string().trim().max(255).regex(/^[^\s@]+@[^\s@]+$/),
})

export function readLoginPrefill(state: unknown): string | null {
  const parsed = loginPrefillSchema.safeParse(state)
  return parsed.success ? parsed.data.email : null
}
```

```ts
// LoginForm — valor inicial
defaultValues: { ...loginFormDefaults, email: readLoginPrefill(history.state) ?? '' }
```

Com o e-mail preenchido, o foco inicial vai para o campo de senha.

### 9.3. Spec 11

Referências a `/login?email=...` passam a valer como `router.push({ name: 'login', state: { email } })`, conforme a seção 9.2.

---

## 10. Critérios de aceite

- [x] F5 numa rota protegida com sessão válida: a tela de carregamento aparece (se passar de 150 ms) e a rota volta a ser exibida, sem passar pelo login.
- [x] F5 sem sessão numa rota protegida: vai para o login com `redirect`; após entrar, volta para a rota original.
- [x] Acessar `/` sem sessão: vai para o login sem `redirect`.
- [x] Acessar `/login` ou `/cadastro` com sessão: vai para `home`.
- [x] Acessar `/login?redirect=//site-falso.com` com sessão: vai para `home`.
- [x] Rota com `roles: ['admin']` acessada por `cook`: tela "Acesso negado".
- [x] Rota sem `meta` exige login.
- [x] `roles` de uma rota pai valem para as filhas.
- [x] F5 sem internet: aviso de sem conexão; ao voltar a internet, a sessão é restaurada sozinha, sem pedir login. (Conferido pelos testes do `App.vue`; não reproduzido no navegador.)
- [x] Refresh falhando durante o uso leva ao login com `redirect` da tela atual.
- [x] Logout em uma aba leva as outras abas abertas em rotas protegidas para o login.
- [x] Muitas navegações seguidas logo após abrir a página geram **uma** chamada a `/auth/refresh`.
- [x] O título da aba muda a cada tela, no formato "Título | RistoApp".
- [x] Leitores de tela anunciam o título a cada navegação. (Conferido por teste; o painel do navegador usado no teste estava oculto e não roda `requestAnimationFrame`.)
- [ ] F5 em `/cadastro` na Vercel abre a tela de cadastro (rewrite configurado). **Pendente:** o `vercel.json` entra com o deploy (README §9).
- [x] Nenhuma guarda usa `next()`.
- [x] A guarda é instalada no `main.ts`, depois do Pinia e antes do `app.use(router)`.
- [x] O e-mail vindo do cadastro chega ao login pelo estado do histórico, e não pela URL.
- [x] O fluxo cadastro → login → F5 → logout funciona de ponta a ponta com a `SessionPreviewView`.

## 11. Casos de teste

Com `vitest`, um router de teste criado com `createMemoryHistory` e a store com o `authService` substituído por mock.

### Store — `bootstrap()`

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 01 | Refresh `200` | `status = 'authenticated'`, `bootstrapError = null` |
| 02 | Refresh `401 SESSION_INVALID` | `status = 'anonymous'`, `bootstrapError = null` |
| 03 | Refresh com erro de rede | `status = 'unknown'`, `bootstrapError = 'offline'` |
| 04 | Três chamadas simultâneas | `authService.refresh` chamado 1 vez |
| 05 | Chamada com `status = 'authenticated'` | Nenhuma chamada ao serviço |
| 06 | Após `offline`, nova chamada com rede de volta | Novo refresh, `status = 'authenticated'` |

### Guarda

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 07 | Sem sessão, rota protegida `/estoque` | `{ name: 'login', query: { redirect: '/estoque' } }` |
| 08 | Sem sessão, `/` | `{ name: 'login' }` sem `redirect` |
| 09 | Sem sessão, `/cadastro` | Permitido |
| 10 | Com sessão, `/login` | `home` |
| 11 | Com sessão, `/login?redirect=/estoque` | `/estoque` |
| 12 | Com sessão, `/login?redirect=https://x.com` | `home` |
| 13 | `cook` em rota `roles: ['admin']` | `forbidden` |
| 14 | `admin` em rota `roles: ['admin']` | Permitido |
| 15 | `stockist` em filha de rota pai com `roles: ['admin']` | `forbidden` |
| 16 | Rota sem `meta`, sem sessão | Login |
| 17 | `bootstrapError = 'offline'` | Permitido (sem redirecionar) |
| 18 | `status` muda para `anonymous` numa rota protegida | `router.replace` para o login com `redirect` |
| 19 | `status` muda para `anonymous` em `/cadastro` | Nenhuma navegação |
| 20 | Navegar para rota com `meta.title = 'Entrar'` | `document.title = 'Entrar \| RistoApp'` |

### Telas

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 21 | `SessionSplash` com refresh de 100 ms | Não aparece |
| 22 | `SessionSplash` com refresh de 500 ms | Aparece após 150 ms |
| 23 | `SessionOfflineNotice` — clicar em "Tentar novamente" | Emite `retry` |
| 24 | `SessionOfflineNotice` — evento `online` | Emite `retry` |
| 25 | `ForbiddenView` — botão | Navega para `home` |
| 26 | `SessionPreviewView` — "Sair" | `auth.logout()` chamado |
| 27 | `App.vue` após navegação | Região `aria-live` com o título da página |

### Ajuste da Spec 10

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 28 | `readLoginPrefill({ email: 'a@b.com' })` | `'a@b.com'` |
| 29 | `readLoginPrefill({ email: '<script>' })` | `null` |
| 30 | `readLoginPrefill(null)` | `null` |
| 31 | Login aberto com e-mail no estado | Campo preenchido, foco na senha |

> **Revisão 4 (2026-11-17):** o guard não consulta a sessão nas rotas com `meta.device` (Modo Operacional, decisão 34 do acordo do `operational`): sem `bootstrap` nem `POST /auth/refresh` em `/dispositivo/*`, mesmo com o cookie de um usuário no navegador. O `App.vue` também não mostra a tela "Verificando sua sessão" nem o aviso de sem conexão nessas rotas. Ao sair para uma rota do app, a sessão é consultada como antes. Testes em `features/auth/route.test.ts` e `App.test.ts`.

> **Revisão 5 (2026-12-05) — NAV-03:** o destino pós-login e o da raiz são o início do papel: o admin no Painel, o estoquista no Estoque e o cozinheiro em Produções. A guarda desvia a rota `painel` (só admin) para `homeRouteNameFor(role)`. Ver [NAV-03](../../nav/completed/SPEC-03-ADMIN-HOME-NAV.md).
