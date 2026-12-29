# Spec 12 — Rotas, Guardas e Inicialização da Sessão

| Campo        | Valor                                                     |
|--------------|-----------------------------------------------------------|
| Status       | Concluída (2026-09-25) — revisão 1; rewrite da Vercel pendente |
| Camada       | Frontend (Vue 3 + Vue Router)                             |
| Dependências | Specs 06 (refresh), 09 (sessão), 10 (login), 11 (cadastro), UI-01 |
| Bloqueia     | Todas as telas protegidas (`inventory` e seguintes)       |
| Referência   | RFC — Seção 7.1 (Silent Refresh no F5); checklist do frontend (guardas por `role`) |

> **Revisão 5 (2026-12-12) — Auth 21:** nova rota `recover-password` (`/recuperar-senha`, `guestOnly`) em `authRoutes`; o `parseRedirect` recusa `/recuperar-senha`.

> **Revisão 2 (2026-10-01) — [Spec 15](./SPEC-15-FRONT-PASSWORD-CHANGE-AUTH.md):** nova rota `change-password` (`/nova-senha`, `guestOnly`, com `beforeEnter` que exige etapa válida).
>
> **Revisão 1 (2026-09-25) — implementação:** (1) **`watch` da guarda só reage a `authenticated → anonymous`.** O código da §7 também reagia ao primeiro refresh (`unknown → anonymous`, e `unknown → anonymous → unknown` sem rede); nesse momento a rota atual ainda é a inicial do Vue Router, sem `matched`, e parece protegida: um F5 em `/cadastro` sem sessão ia ao login e o aviso de sem conexão não aparecia (casos 09 e 17). (2) O `watch` usa a mesma regra da guarda para a `home`: login **sem** `redirect` (`loginFor`). (3) **"Tentar novamente"** (`App.vue`): `router.replace({ path, query, hash, force: true })` (sem `force`, navegar para a rota atual é ignorado e a guarda não roda: um retry sem sessão deixaria o usuário numa tela protegida); o aviso continua na tela, com o botão carregando (prop `retrying` do `SessionOfflineNotice`), até o retry decidir o destino (senão a tela ficava em branco). (4) `router.ts` exporta o router como `default`, deixa de descobrir rotas por `import.meta.glob` e mantém `createWebHistory(import.meta.env.BASE_URL)`. (5) As §9.2 e §9.3 já tinham sido implementadas nas Specs 10 e 11. (6) A `SessionPreviewView` mostra o papel em PT-BR (Administrador, Estoquista, Cozinheiro). (7) Testes além da §11: `router.test.ts` (rota desconhecida), `App.test.ts` (carregamento, sem conexão, retry com e sem sessão). (8) O teste de ponta a ponta revelou um bug de validação nos formulários de login e cadastro, corrigido em commit separado (Specs 10 e 11, R3). (9) O `vercel.json` continua nas pendências do README (§9).

## 1. Objetivo

Fechar o fluxo de autenticação no frontend: (1) **restaurar a sessão ao abrir ou recarregar a página (F5)** chamando `/auth/refresh` antes de decidir o destino; (2) **proteger as rotas** (sem login → login; logado não vê login nem cadastro; sem o papel exigido → "acesso negado"); (3) **reagir à sessão que cai** a qualquer momento (refresh falhou, logout em outra aba); (4) títulos de página, anúncio de navegação para leitores de tela e tela de carregamento inicial. Resultado: cadastro → login → F5 → continua logado → logout, de ponta a ponta.

## 2. Escopo

**Dentro:** rotas da feature `auth` e composição no `router.ts`; tipagem do `meta` das rotas; guarda global de autenticação e papéis; `bootstrap` na store; telas de carregamento, sem conexão e acesso negado; tela provisória de sessão para a rota `home`; ajustes pendentes nas Specs 09, 10 e 11.

**Fora:** página 404 (rotas desconhecidas vão para `home`; a guarda decide o resto); menu, cabeçalho e layout do painel logado (spec do `inventory`); testes ponta a ponta no navegador (recomendados na Spec 10 §11).

## 3. Estrutura de arquivos

| Arquivo | Ação |
|---------|------|
| `frontend/src/App.vue` | alterar (carregamento, sem conexão, anúncio de rota) |
| `frontend/src/main.ts` | alterar (simplifica `onSessionExpired`, §9.1) |
| `frontend/src/router.ts` | alterar (cria o router e compõe as rotas das features) |
| `frontend/src/features/auth/components/SessionOfflineNotice.vue`, `SessionSplash.vue` | criar |
| `frontend/src/features/auth/route.ts` | alterar (rotas da feature e guarda de autenticação; arquivo único: mesma responsabilidade) |
| `frontend/src/features/auth/store.ts` | alterar (`bootstrap()` e `bootstrapError`) |
| `frontend/src/features/auth/views/ForbiddenView.vue` | criar |
| `frontend/src/features/auth/views/SessionPreviewView.vue` | criar (**PROVISÓRIA**, até existir a home do `inventory`) |

## 4. Metadados das rotas

`declare module 'vue-router'` em `router.ts`: `RouteMeta` com `public?: boolean` (acessível sem login), `guestOnly?: boolean` (só para quem NÃO está logado: login e cadastro; implica `public`), `roles?: Role[]` (papéis permitidos; ausente = qualquer logado), `title?: string` (título da aba).

**Protegida por padrão:** rota sem `meta` exige login; só é pública a que declara `public: true` ou `guestOnly: true`. O contrário (`requiresAuth: true`) deixaria aberta uma rota nova esquecida sem `meta`; com a regra adotada o esquecimento no máximo pede login onde não precisava, o que aparece no primeiro teste. A Spec 09 §8 usava `meta.requiresAuth`: esta spec a substitui (§9.1).

**Herança:** a guarda lê o `meta` de todas as rotas do caminho (`to.matched`); `roles` de uma rota pai vale para as filhas (proteger um módulo inteiro, ex.: `/relatorios/*` só `admin`, num lugar só).

## 5. Rotas — `features/auth/route.ts`

`authRoutes: RouteRecordRaw[]`, todas com `component: () => import(...)` (sob demanda: cada tela vira arquivo separado no build):

| Caminho | Nome | View | `meta` |
|---------|------|------|--------|
| `/login` | `login` | `LoginView.vue` | `{ guestOnly: true, title: 'Entrar' }` |
| `/cadastro` | `register` | `RegisterView.vue` | `{ guestOnly: true, title: 'Cadastro' }` |
| `/acesso-negado` | `forbidden` | `ForbiddenView.vue` | `{ title: 'Acesso negado' }` |

Caminhos em português (aparecem na barra de endereço); **nomes** das rotas em inglês (só no código). O `redirectSchema` da Spec 10 já recusa `/login` e `/cadastro` como destino de volta.

### 5.1. Composição — `router.ts`

`createRouter({ history: createWebHistory(), routes: [...authRoutes, { path: '/', name: 'home', component: () => import('@/features/auth/views/SessionPreviewView.vue') /* PROVISÓRIO: trocar pela home do inventory */, meta: { title: 'Início' } }, { path: '/:pathMatch(.*)*', redirect: { name: 'home' } }], scrollBehavior: (_to, _from, saved) => saved ?? { top: 0 } })`; `export default router`.
- **A guarda não é instalada aqui**, e sim no `main.ts`, depois do Pinia (§9.1): o `router.ts` é importado antes do Pinia e a guarda usa a store ("getActivePinia was called with no active Pinia").
- `router.ts` é o ponto de composição das rotas das features (só ele, `main.ts` e `App.vue` conhecem várias features). Rota desconhecida vai para `home` e a guarda decide o resto.
- **Deploy na Vercel:** com `createWebHistory`, o F5 em `/cadastro` pede esse caminho ao servidor; o `vercel.json` precisa de *rewrite* de todas as rotas para `/index.html`, senão 404 (se já existir para outras rotas, nada muda).

## 6. Inicialização da sessão — `store.ts`

Complemento da store da Spec 09: `bootstrapError: ref<'offline' | null>` e `bootstrapInFlight`. `bootstrap()`: retorna se `status !== 'unknown'`; senão (uma promessa compartilhada, `bootstrapInFlight ??=`) zera `bootstrapError`, chama `refresh()`; em erro com `code === 'NETWORK_ERROR'` → `status = 'unknown'` e `bootstrapError = 'offline'` (outros erros, como `401 SESSION_INVALID`: o `refresh()` já chamou `clearSession()` e o `status` ficou `'anonymous'`); `finally` libera a promessa. `bootstrap` e `bootstrapError` entram no retorno da store.

| Resultado do refresh | `status` | `bootstrapError` | O que a tela mostra |
|----------------------|----------|------------------|---------------------|
| `200` | `authenticated` | `null` | A rota pedida |
| `401 SESSION_INVALID` (sem cookie, expirado, revogado) | `anonymous` | `null` | Login (se a rota for protegida) |
| Erro de rede | `unknown` | `offline` | Aviso de sem conexão, com "Tentar novamente" |
| `5xx` ou resposta fora do contrato | `anonymous` | `null` | Login |

- **Erro de rede não leva ao login:** a sessão pode estar válida (só a internet caiu); o login também falharia sem conexão e o usuário digitaria a senha à toa; com o aviso ele tenta de novo e continua logado.
- **Uma única chamada:** a guarda chama `bootstrap()` antes de toda navegação, mas o refresh só ocorre com `status = 'unknown'`; chamadas simultâneas recebem a mesma promessa.
- **Custo aceito:** toda visita ao login sem sessão faz um `/auth/refresh` que responde `401`. Evitável com um cookie auxiliar legível pelo JavaScript ("há sessão"), mas acrescenta estado a manter sincronizado: não adotado no MVP.

## 7. Guarda — `installAuthGuard`

Helpers sobre `to.matched`: `isPublic` (algum `meta.public` ou `meta.guestOnly`), `isGuestOnly`, `requiredRoles` (`flatMap` de `meta.roles`). `installAuthGuard(router)`:
- `router.beforeEach(async (to) => ...)`: `await auth.bootstrap()`; `bootstrapError === 'offline'` → `true` (o `App.vue` mostra o aviso; não decide nada); `isGuestOnly(to) && isAuthenticated` → `parseRedirect(to.query.redirect) ?? { name: 'home' }`; `!isPublic(to) && !isAuthenticated` → `to.name === 'home' ? { name: 'login' } : { name: 'login', query: { redirect: to.fullPath } }`; `roles.length > 0 && !hasRole(...roles)` → `{ name: 'forbidden', replace: true }`; senão `true`.
- `router.afterEach`: `document.title = '<título da última rota com meta.title> | RistoApp'`, ou `'RistoApp'`.
- `watch(() => auth.status, ...)` para a sessão que cai depois da navegação (refresh falhou, logout em outra aba): se `anonymous` e a rota atual não é pública → `router.replace({ name: 'login', query: { redirect: current.fullPath } })` (R1: só reage a `authenticated → anonymous`; na `home`, sem `redirect`).

| Situação | Resultado |
|----------|-----------|
| Rota protegida, sem sessão | Login, com `redirect` para voltar depois |
| Rota `home`, sem sessão | Login, **sem** `redirect` (voltar para `/` já é o padrão) |
| Login ou cadastro, com sessão | Destino do `redirect` validado, ou `home` |
| Rota com `roles`, papel não permitido | "Acesso negado" |
| Sessão cai numa rota protegida | Login, com `redirect` para a rota atual |
| Sessão cai numa rota pública | Nada muda |

- **Guardas retornam o destino** (`return { name: 'login' }`), sem `next()` (forma recomendada desde o Vue Router 4 e a única do projeto).
- **A guarda de papéis é conveniência, não segurança:** evita mostrar telas inúteis; quem garante a permissão é o backend (`require_roles`, Spec 08) (quem alterar o JavaScript verá a tela, mas cada chamada à API voltará `403`).
- O `redirect` é sempre lido com `parseRedirect` (Spec 10 §4.2), nunca direto da URL.

## 8. Telas

### 8.1. `App.vue`

Template: `SessionOfflineNotice v-if="auth.bootstrapError === 'offline'" @retry="retry"`; `SessionSplash v-else-if="auth.status === 'unknown'"`; `RouterView v-else`; mais `<p class="sr-only" aria-live="polite">{{ announcement }}</p>`. `router.afterEach` zera `announcement` e, em `requestAnimationFrame`, define `document.title`. `retry()`: `await auth.bootstrap()` e, sem `bootstrapError`, `router.replace(route.fullPath)` (R1: com `force: true`). **Anúncio de navegação:** numa SPA trocar de tela não recarrega a página e o leitor de tela não percebe; a região `aria-live` anuncia o título ("Entrar | RistoApp") a cada navegação.

### 8.2. `SessionSplash.vue`

Mostrada enquanto o refresh inicial não termina (normalmente < 0,5 s): `BrandLogo` e `BaseSpinner` (`label="Verificando sua sessão"`) centralizados sobre `background`. **Aparece só após 150 ms** (`setTimeout` liga a visibilidade): se o refresh terminar antes, a tela não pisca.

### 8.3. `SessionOfflineNotice.vue`

`BaseAlert tone="neutral"` com título "Sem conexão com o servidor" e texto "Verifique sua internet. Sua sessão continua salva neste dispositivo."; `BaseButton` "Tentar novamente" (emite `retry`; `loading` enquanto tenta, R1: prop `retrying`); **tenta sozinho quando a conexão volta**: evento `online` do navegador (`useEventListener(window, 'online', ...)` do `@vueuse/core`, já instalado) emite `retry`.

### 8.4. `ForbiddenView.vue`

Título "Acesso negado", texto "Seu perfil não tem permissão para acessar esta página. Se precisar desse acesso, fale com o administrador do restaurante.", `BaseButton` "Voltar ao início" (rota `home`). Rota protegida, sem `roles` (qualquer logado a vê).

### 8.5. `SessionPreviewView.vue` (provisória)

`home` até existir a tela inicial do `inventory` (valida o fluxo inteiro agora): mostra `user.name`, `company.trade_name` e o papel (PT-BR, R1) num `BaseCard`; botão "Sair" chama `auth.logout()` (a navegação ao login é do `watch` da guarda, sem código na tela). **Remover quando a `home` apontar para o `inventory`** (comentário `// PROVISÓRIO` marca o import no `router.ts`).

## 9. Ajustes em specs anteriores

### 9.1. Spec 09 — `main.ts`

O `onSessionExpired` só limpa a sessão (a navegação ao login é do `watch` da guarda, que cobre também o logout em outra aba) e a guarda é instalada **depois** do Pinia e **antes** do `app.use(router)`: `app.use(pinia)`; `app.use(VueQueryPlugin, { queryClient })`; `useAuthStore(pinia)`; `configureSession({ getAccessToken: () => auth.accessToken, refreshSession: () => auth.refresh(), onSessionExpired: () => auth.clearSession() })`; `installAuthGuard(router)` (precisa do Pinia ativo e vir antes da primeira navegação); `app.use(router)`; `app.mount('#app')`. A ordem importa: `app.use(router)` dispara a primeira navegação, que precisa da guarda instalada e do cliente HTTP configurado. O `meta.requiresAuth` da Spec 09 deixa de existir (§4).

### 9.2. Spec 10 — e-mail preenchido vindo do cadastro

A Spec 11 §6 previa levar o e-mail ao login pela URL (`/login?email=...`). **Esta spec muda para o estado do histórico:** no link "Fazer login" do erro `EMAIL_ALREADY_REGISTERED`, `router.push({ name: 'login', state: { email: values.email } })`. **Motivo:** e-mail na URL fica no histórico, pode ser copiado com o link e aparece nos logs de acesso da Vercel; `history.state` não sai do navegador. No login, o valor é validado com zod antes de preencher: `loginPrefillSchema = z.object({ email: z.string().trim().max(255).regex(/^[^\s@]+@[^\s@]+$/) })` e `readLoginPrefill(state: unknown): string | null` (`safeParse`; em `schemas/login.schema.ts`); o `LoginForm` usa `defaultValues: { ...loginFormDefaults, email: readLoginPrefill(history.state) ?? '' }` e, com e-mail preenchido, o foco inicial vai para a senha.

### 9.3. Spec 11

Referências a `/login?email=...` passam a valer como `router.push({ name: 'login', state: { email } })` (§9.2).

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
