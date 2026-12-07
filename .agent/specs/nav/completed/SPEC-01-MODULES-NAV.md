# Spec NAV-01 — Rotas dos módulos e tela "em desenvolvimento"

| Campo        | Valor                                                     |
|--------------|-----------------------------------------------------------|
| Status       | Concluída (2026-09-29) — revisão 5                        |
| Camada       | Frontend (Vue 3 + TypeScript + Vue Router)                |
| Dependências | Spec UI-03 (layout principal e contrato de navegação), Spec UI-01 (componentes primitivos), Specs 10 e 12 (login, proteção de rotas e sessão) |
| Bloqueia     | As specs de cada módulo (Painel, Estoque, Movimentações, Contagem, Compras, Configurações): cada uma substitui a view "em desenvolvimento" do seu módulo |
| Referência   | `.agent/docs/components/figma/` (links com `node-id` em `LINKS.md`) — "Aside - LeftSidebar (Light)" (itens e ícones da navegação). A tela "em desenvolvimento" não tem Figma (ver D1) |

> **Revisão 5 (2026-10-01) — teste intermitente (decisão do usuário):** o caso 05 de `src/router.test.ts` às vezes passava dos 5 s com a suíte inteira: a primeira navegação compilava as páginas preguiçosas dentro do tempo do teste. Um `beforeAll` (prazo de 60 s) carrega uma vez todos os `component: () => import(...)` das rotas, e os testes continuam com as páginas reais (o último bloco monta o `MainLayout` de verdade, então não dá para trocá-las por stub). O caso caiu de até 6 s para cerca de 10 ms. Aprendizado em skill `tdd` §5.2.

> **Revisão 4 (2026-10-01) — Configurações ([Team 04](../../team/completed/SPEC-04-FRONT-LIST-TEAM.md)):** `settingsRoutes` vira `createSettingsRoutes(pages)`, rota-mãe com `roles: ['admin']` que redireciona para `/configuracoes/equipe`; o `router.ts` passa as rotas do `team` como filhas. `SettingsView.vue` removida.

> **Revisão 3 (2026-09-29) — implementação (decisões do usuário e achados):**
> (1) **Composição das rotas no `router.ts` (decisão do usuário):** `app-shell-routes.ts` em `shared/layout/` importaria de `features/`, o que a regra proíbe. A rota-mãe fica no `router.ts`, que exporta `routes`, `createAppRouter(history, { reload })`, `scrollBehavior`, `tabTitle`, `NOT_FOUND_ROUTE_NAME` e `CHUNK_RELOAD_KEY`, sem export padrão. O `main.ts` cria o router do navegador; testes e stories criam um em memória com as mesmas rotas. O `reload` é injetável porque o jsdom não navega (padrão: `window.location.assign`).
> (2) **Stories com as rotas reais** em `src/AppShell.stories.ts` ("Layout/AppShell", sob `/app`, porque o router do Storybook já tem `/`). O `MainLayout.stories.ts` continua com rotas fictícias. Axe sem violações.
> (3) **Testes:** casos 01–13, 17 e 18 em `src/router.test.ts`, que substitui o teste antigo (curinga → `home`, instável). Casos 14–16 em `MainLayout.test.ts`; 19–20 em `BaseEmptyState.test.ts`; 07 também em `useLogin.test.ts`. Mutações conferidas: recarga única, formato do título e `/` sem sessão.
> (4) **Título:** o `afterEach` sai de `features/auth/route.ts` e vai para o `createAppRouter`, no formato "· RistoApp"; o teste do título da guarda passou para `router.test.ts`, e o `App.test.ts` registra o mesmo formato no seu router de teste.
> (5) **`home` → `HOME_ROUTE_NAME`** também no `useRegister.ts` (após o cadastro), na `ForbiddenView.vue` ("Voltar ao início"), nos testes e na rota `/` do Storybook (`.storybook/preview.ts`), que agora se chama `painel`. Sem essa troca, esses pontos apontariam para uma rota que não existe mais.
> (6) `SessionPreviewView.vue` e o teste dela removidos (decisão da Etapa 0).
> (7) Erro de arquivo ausente reconhece também a mensagem do Firefox ("error loading dynamically imported module").
> (8) **Não verificado de ponta a ponta com o backend** (Docker parado nesta sessão): login → Painel, "Sair" e `/compras` sem sessão ficam no roteiro manual da Etapa 5; os três fluxos estão cobertos pelos testes do router e da guarda.
>
> **Revisão 2 (2026-09-29) — confirmações da Etapa 0 (decisões do usuário):**
> (1) **Arquivo de rotas por módulo:** `features/<módulo>/route.ts` (singular), como manda `rules/frontend-architecture.md` §1 e como já é em `features/auth/route.ts`. Onde esta spec diz `routes.ts`, leia-se `route.ts`.
> (2) **Pastas (D2):** as seis da §3 ficam como estão. O módulo `inventory` do backend ainda está vazio e não define o recorte.
> (3) **Proteção (C2):** a guarda da Spec 12 já protege toda rota que não tenha `meta.public` ou `meta.guestOnly`. A rota-mãe não precisa de marcação.
> (4) **Rota inicial provisória (C3, C4):** a rota `/` com o nome `home` abria a `SessionPreviewView` (Spec 12 §8.5). A view e o teste dela são removidos; os usos de `{ name: 'home' }` (guarda, `useLogin`, Storybook e testes) passam ao `HOME_ROUTE_NAME`. O `/` redireciona ao Painel pela rota-mãe.
> (5) **Curinga e título (C5):** a rota curinga pública (`/:pathMatch(.*)*` → `home`) é substituída pela `nao-encontrada` da §10.2. O título da aba era definido num `afterEach` de `features/auth/route.ts`, no formato "Entrar | RistoApp"; ele passa ao `router.ts` no formato da D7 ("Entrar · RistoApp"), e o teste acompanha.
> (6) **Logout (§2):** a rota de logout não existia. Ela é criada pela UI-03 (revisão 3): `/sair`, nome `logout`, pública.
>
> **Revisão 1 (2026-09-29) — caminho das referências (usuário):** os frames do Figma ficam em `.agent/docs/components/figma/`, e não em `.agent/docs/layout/figma/` (pasta que não existe). Corrigido na linha "Referência". Índice da série criado em `specs/nav/README.md` e documentação do módulo em `docs/nav/`.

> **Revisão 6 (2026-10-13) — Transactions 05:** `/movimentacoes` deixou de ser provisória e ganhou `roles` admin e estoquista; o caso 17 passou a usar `/compras`.

> **Revisão 7 (2026-12-03) — Inventory 34:** o menu do cozinheiro perde o Estoque e ganha "Minhas movimentações" (`/minhas-movimentacoes`, `order: 30`, só `cook`). O guard passa a exigir que cada rota do caminho com `roles` aceite o papel (antes juntava os papéis de todas): uma filha mais estreita que a mãe continua estreita. Ver [Inventory 34](../../inventory/completed/SPEC-34-FRONT-COOK-MY-MOVEMENTS-INVENTORY.md).

> **Revisão 8 (2026-12-05) — NAV-03:** o Painel passa a ser só do admin (`roles: ['admin']`); `HOME_ROUTE_NAME` é o início do admin e cada papel tem o seu (`homeRouteNameFor`: estoquista em `estoque`, cozinheiro em `producao`). A guarda leva quem não é admin da rota `painel` ao início do papel, sem "Acesso negado"; o destino pós-login (§10.6) é o início do papel. Ver [NAV-03](../SPEC-03-ADMIN-HOME-NAV.md).
>
> **Numeração:** esta spec abre a série **NAV**, separada das séries de autenticação e UI (decisão do usuário). Mudanças futuras na estrutura de rotas (permissões por perfil, submenus) entram como NAV-02, NAV-03 etc.

---

## 1. Objetivo

Ligar o `MainLayout` (UI-03) ao router da aplicação e criar uma rota para cada item da sidebar: Painel, Estoque, Movimentações, Contagem, Compras e Configurações. Enquanto um módulo não existe, sua rota mostra uma tela padrão avisando que ele está em desenvolvimento. Depois desta spec, o usuário autenticado navega por todo o sistema, e cada módulo novo só precisa trocar **um arquivo**: a sua própria view.

## 2. Escopo

**Dentro do escopo**
- Rota-mãe autenticada com o `MainLayout` e as seis rotas filhas, com o `meta` definido na UI-03 (`title` e `nav`).
- Arquivo de rotas por módulo (`features/<módulo>/routes.ts`) e uma view por módulo.
- Primitivo novo `BaseEmptyState` e a tela `ModuleUnderConstruction`, que o usa.
- Redirecionamento de `/` e do pós-login para o Painel.
- Página "não encontrada" dentro da área autenticada.
- Título da aba do navegador por página, rolagem ao topo na troca de página e recuperação de falha ao carregar uma página após uma atualização do sistema.
- Stories e testes.

**Fora do escopo**
- O conteúdo real de qualquer módulo (cada um terá spec própria).
- Permissões por perfil (quem vê qual item): depende do módulo de cargos.
- Rotas das telas públicas (login, cadastro, logout), que já existem e não mudam, exceto o destino após o login (§10.6).

---

## 3. Inventário: rotas a criar

| Item da sidebar | Caminho | Nome da rota | Ícone (`@lucide/vue`) | `order` | Pasta do módulo |
|-----------------|---------|--------------|-----------------------|---------|-----------------|
| Painel | `/painel` | `painel` | `LayoutGrid` | 10 | `features/dashboard/` |
| Estoque | `/estoque` | `estoque` | `Box` | 20 | `features/inventory/` |
| Movimentações | `/movimentacoes` | `movimentacoes` | `ArrowLeftRight` | 30 | `features/movements/` |
| Contagem | `/contagem` | `contagem` | `ClipboardList` | 40 | `features/stock-count/` |
| Compras | `/compras` | `compras` | `ShoppingCart` | 50 | `features/purchasing/` |
| Configurações | `/configuracoes` | `configuracoes` | `Settings` | 60 | `features/settings/` |

- **Caminhos em português**, sem acentos: são o que o usuário vê na barra de endereço.
- **Nomes de rota iguais ao caminho.** O `HOME_ROUTE_NAME` da UI-03 (`'painel'`) fica confirmado.
- **Pastas em inglês**, como a `features/auth/` que já existe (ver D2).
- **`order` de 10 em 10**, para um módulo novo entrar entre dois existentes sem renumerar os outros.

---

## 4. Recomendações

| # | Recomendação | Motivo |
|---|--------------|--------|
| R1 | **Uma view por módulo, mesmo que hoje as seis sejam iguais.** Cada `features/<módulo>/views/<Módulo>View.vue` só renderiza `<ModuleUnderConstruction />` | Quando o Estoque for construído, a spec dele troca só o `InventoryView.vue`. Nenhum outro arquivo muda, e os commits de cada módulo não se misturam |
| R2 | **Cada módulo declara as próprias rotas** em `features/<módulo>/routes.ts`, e o router só as junta sob o `MainLayout` | As subrotas futuras de um módulo (`/estoque/itens/:id`) ficam na pasta dele. O arquivo central do router não cresce a cada módulo |
| R3 | **Carregamento sob demanda** (`() => import(...)`) de todas as views e do próprio `MainLayout` | Quem abre a tela de login não baixa o layout interno nem os módulos. Cada módulo vira um arquivo separado no pacote final |
| R4 | **A tela "em desenvolvimento" lê o título e o ícone do `meta` da rota**, sem receber props | O nome do módulo fica escrito em um lugar só (o `meta`), o mesmo que a sidebar e o breadcrumb usam (R1 da UI-03) |
| R5 | **Título da aba e rolagem ao topo a cada troca de página** | O título da aba é o primeiro texto que o leitor de tela anuncia ao mudar de página, e é por ele que o usuário encontra a aba certa entre várias. A rolagem ao topo evita abrir uma página já rolada até a metade. O foco no conteúdo já é feito pela UI-03 (R7) |
| R6 | **Recarregar a página uma vez quando um arquivo de página não for encontrado** | Com carregamento sob demanda, quem está com o sistema aberto durante uma atualização pode pedir um arquivo que não existe mais. Sem tratamento, o clique no menu "não faz nada". Uma recarga resolve; o limite de uma vez evita um ciclo infinito |

---

## 5. Dependências novas

Nenhuma.

---

## 6. Estrutura de arquivos

```
frontend/src/
├── <router da aplicação (Specs 10 e 12)>          # ALTERAR — rota-mãe, redirecionamentos, título, rolagem, recuperação (§10)
├── <destino pós-login (Spec 10)>                  # ALTERAR — passa a ser o Painel (§10.6)
├── features/
│   ├── dashboard/
│   │   ├── routes.ts                              # CRIAR
│   │   └── views/DashboardView.vue                # CRIAR — <ModuleUnderConstruction />
│   ├── inventory/
│   │   ├── routes.ts
│   │   └── views/InventoryView.vue
│   ├── movements/
│   │   ├── routes.ts
│   │   └── views/MovementsView.vue
│   ├── stock-count/
│   │   ├── routes.ts
│   │   └── views/StockCountView.vue
│   ├── purchasing/
│   │   ├── routes.ts
│   │   └── views/PurchasingView.vue
│   └── settings/
│       ├── routes.ts
│       └── views/SettingsView.vue
└── shared/
    ├── components/
    │   ├── index.ts                               # ALTERAR — exportar BaseEmptyState
    │   └── BaseEmptyState/
    │       ├── BaseEmptyState.vue
    │       ├── BaseEmptyState.stories.ts
    │       └── BaseEmptyState.test.ts
    └── layout/
        └── MainLayout/
            ├── navigation.ts                      # CONFERIR — HOME_ROUTE_NAME = 'painel'
            ├── ModuleUnderConstruction.vue        # CRIAR
            ├── NotFoundView.vue                   # CRIAR (§10.5)
            ├── app-shell-routes.ts                # CRIAR — junta as rotas dos módulos
            ├── MainLayout.stories.ts              # ALTERAR — usar as rotas reais
            └── MainLayout.test.ts                 # ALTERAR — casos da §13
```

**Por que `ModuleUnderConstruction` fica em `shared/layout/` e não em `shared/components/`:** ele depende do contrato de `meta` da UI-03 e da rota atual. Não é um primitivo; é uma peça da área interna. O primitivo reutilizável é o `BaseEmptyState`, que ele usa.

---

## 7. Tokens de design

Nenhum token novo. O `BaseEmptyState` usa só tokens da UI-01.

---

## 8. Convenções

Valem as convenções da UI-01, UI-02 e UI-03. Além delas:

- **Toda rota da área interna tem `meta.title`.** Sem ele, a página fica sem breadcrumb e sem título de aba (a UI-03 avisa no console em desenvolvimento).
- **Só as rotas de primeiro nível dos módulos têm `meta.nav`.** Subrotas futuras (`/estoque/itens/:id`) têm só `meta.title`; o item "Estoque" continua ativo nelas (UI-03, §10.8).
- **Cada página tem um único `<h1>`.** O layout não tem `<h1>` (o breadcrumb não é título), então ele sempre vem do conteúdo. Na tela "em desenvolvimento", é o título do módulo.

---

## 9. Divergências e decisões

| # | Ponto | Situação | Decisão adotada |
|---|-------|----------|-----------------|
| D1 | Tela "em desenvolvimento" sem Figma | — | Visual montado com `BaseEmptyState`, `BaseIconTile` e `BaseButton` (§10.3 e §10.4). **Validar com o design** pela story |
| D2 | Nome das pastas dos módulos | A UI-01 cita um módulo `inventory`; as pastas existentes estão em inglês (`features/auth/`) | Uma pasta por item da sidebar, em inglês (§3). **Confirmar na implementação** com os nomes dos módulos do backend. Se o `inventory` do backend abranger estoque, movimentações e contagem, as três views podem ficar em `features/inventory/`, sem mudar caminhos, nomes nem `meta` |
| D3 | Ícone de Estoque | O Figma mostra um cubo | `Box` do Lucide, o mais próximo do desenho |
| D4 | Ícone de Compras | O Figma mostra um carrinho com um traço diagonal | `ShoppingCart`. O traço é a alça do carrinho no desenho do Lucide; não é o carrinho "riscado" (`ShoppingCartOff`), que sugeriria "compras desativadas" |
| D5 | Painel também "em desenvolvimento" | Nenhum dos seis módulos existe hoje | O Painel mostra a mesma tela, sem o botão "Voltar ao Painel". Se a implementação encontrar uma tela já existente para algum dos seis, ela é usada no lugar e isso fica registrado numa revisão desta spec |
| D6 | Endereço inexistente na área interna | Hoje ficaria uma área em branco | Página "Página não encontrada" dentro do layout (§10.5) |
| D7 | Formato do título da aba | — | "{título da página} · RistoApp". Rota sem título: só "RistoApp" |

---

## 10. Especificação

Ordem sugerida de implementação: `BaseEmptyState` → `ModuleUnderConstruction` → views e `routes.ts` dos seis módulos → `app-shell-routes.ts` → `NotFoundView` → router (rota-mãe, redirecionamentos, título, rolagem, recuperação) → destino pós-login → stories → testes.

### 10.1. Rotas de um módulo (`features/<módulo>/routes.ts`)

Exemplo do Estoque; os outros cinco seguem a tabela da §3.

```ts
import type { RouteRecordRaw } from 'vue-router'
import { Box } from '@lucide/vue'

export const inventoryRoutes: RouteRecordRaw[] = [
  {
    path: 'estoque',                     // relativo: é filha do MainLayout
    name: 'estoque',
    component: () => import('./views/InventoryView.vue'),
    meta: {
      title: 'Estoque',
      nav: { icon: Box, order: 20 },
    },
  },
]
```

**View de um módulo que ainda não existe:**

```vue
<!-- features/inventory/views/InventoryView.vue -->
<script setup lang="ts">
import ModuleUnderConstruction from '@/shared/layout/MainLayout/ModuleUnderConstruction.vue'
</script>

<template>
  <ModuleUnderConstruction />
</template>
```

### 10.2. Rota-mãe (`app-shell-routes.ts` e router)

```ts
// shared/layout/MainLayout/app-shell-routes.ts
export const appShellRoute: RouteRecordRaw = {
  path: '/',
  component: () => import('./MainLayout.vue'),
  meta: { /* marcação de rota autenticada já usada pelas Specs 10 e 12 */ },
  children: [
    { path: '', redirect: { name: HOME_ROUTE_NAME } },
    ...dashboardRoutes,
    ...inventoryRoutes,
    ...movementsRoutes,
    ...stockCountRoutes,
    ...purchasingRoutes,
    ...settingsRoutes,
    { path: ':pathMatch(.*)*', name: 'nao-encontrada', component: () => import('./NotFoundView.vue'),
      meta: { title: 'Página não encontrada' } },
  ],
}
```

- **Proteção:** a rota-mãe usa a **mesma marcação de rota autenticada** que as Specs 10 e 12 já aplicam (nome do campo conferido na implementação). As filhas herdam. Sem sessão, o guarda existente leva ao login com o endereço de volta, como hoje.
- **Ordem no router:** as rotas públicas (login, cadastro, logout) são registradas **antes** da rota-mãe, para a rota "não encontrada" da área interna não capturar `/login`. Se o router já tiver uma rota curinga pública, ela é substituída por esta.
- **Rota inicial provisória:** se a Spec 12 criou uma página inicial temporária para depois do login, ela passa a redirecionar para `{ name: HOME_ROUTE_NAME }` e sua view é removida.

### 10.3. `BaseEmptyState` (primitivo)

Aviso centralizado para áreas sem conteúdo: módulo em desenvolvimento, página não encontrada e, no futuro, tabelas vazias ("Nenhum item cadastrado").

| Prop | Tipo | Padrão | Descrição |
|------|------|--------|-----------|
| `title` | `string` | — | Título (obrigatório) |
| `description` | `string` | — | Texto de apoio |
| `icon` | `Component` | — | Vira um `BaseIconTile` `brand` `md` acima do título |
| `as` | `'h1' \| 'h2' \| 'h3'` | `'h2'` | Nível do título. `h1` quando o aviso é a página inteira |

| Slot | Uso |
|------|-----|
| `actions` | Botões abaixo do texto |
| `default` | Conteúdo extra entre o texto e as ações |

- Visual: `mx-auto flex max-w-md flex-col items-center text-center`, `py-16 sm:py-24`. Título `mt-5 font-heading text-xl font-semibold text-text`. Descrição `mt-2 text-sm text-body`. Ações `mt-6 flex flex-wrap justify-center gap-3`.
- O ícone é decorativo (o `BaseIconTile` já tem `aria-hidden`).

### 10.4. `ModuleUnderConstruction`

Lê a rota atual (`useRoute()`): `meta.title` e `meta.nav.icon`.

```vue
<BaseEmptyState
  as="h1"
  :icon="route.meta.nav?.icon ?? Construction"
  :title="`${route.meta.title} em desenvolvimento`"
  description="Este módulo ainda está sendo construído. Quando estiver pronto, ele aparecerá aqui automaticamente."
>
  <template v-if="!isHome" #actions>
    <RouterLink v-slot="{ navigate }" :to="{ name: HOME_ROUTE_NAME }" custom>
      <BaseButton variant="secondary" :leading-icon="ArrowLeft" @click="navigate">
        Voltar ao Painel
      </BaseButton>
    </RouterLink>
  </template>
</BaseEmptyState>
```

- **Ícone:** o do próprio módulo (o mesmo da sidebar), para a tela confirmar visualmente onde o usuário está. Sem ícone no `meta`, usa `Construction`.
- **Ação "Voltar ao Painel":** `BaseButton variant="secondary"` com `ArrowLeft`. Como o `BaseButton` da UI-01 é sempre `<button>`, a navegação usa `RouterLink` com `custom`, chamando `navigate` no clique. **Não aparece no próprio Painel** (`isHome`, verdadeiro quando a rota atual é `HOME_ROUTE_NAME`).
- **Rota sem `meta.title`:** título "Módulo em desenvolvimento" e aviso no console em desenvolvimento.

### 10.5. `NotFoundView`

`BaseEmptyState` com `as="h1"`, ícone `SearchX`, título "Página não encontrada", descrição "O endereço acessado não existe ou foi alterado." e a mesma ação "Voltar ao Painel" da §10.4. O breadcrumb mostra "Início › Página não encontrada", e nenhum item da sidebar fica ativo.

### 10.6. Destino após o login (ALTERAR)

- Sem endereço de volta: após o login, o usuário vai para `{ name: HOME_ROUTE_NAME }`.
- Com endereço de volta (o usuário tentou abrir `/compras` sem sessão): continua indo para ele, como hoje.
- Acessar `/login` já autenticado: se as Specs 10 e 12 já redirecionam, o destino passa a ser o Painel.

### 10.7. Router: título, rolagem e recuperação (ALTERAR)

**Título da aba** (`router.afterEach`):

```ts
router.afterEach((to) => {
  document.title = to.meta.title ? `${to.meta.title} · RistoApp` : 'RistoApp'
})
```

Usa o `meta.title` da rota mais específica (`to.meta` já junta os `meta` de `to.matched`). Se as telas públicas já definem títulos por outro mecanismo, ele é unificado neste.

**Rolagem** (`scrollBehavior` do `createRouter`):
- Voltar ou avançar no navegador: posição salva (`savedPosition`).
- Endereço com âncora (`#conteudo`): rola até ela.
- Qualquer outra troca de página: topo (`{ top: 0 }`).

**Recuperação de arquivo de página ausente** (`router.onError`, R6):
- Se o erro for de carregamento de módulo dinâmico (mensagens "Failed to fetch dynamically imported module", "Importing a module script failed" ou `ChunkLoadError`) **e** a chave `ristoapp:chunk-reload` não existir no `sessionStorage`: grava a chave e carrega o endereço de destino com `window.location.assign(to.fullPath)`.
- Se a chave já existir: não recarrega de novo; o erro segue para o console.
- A chave é apagada no primeiro `afterEach` bem-sucedido, para uma futura atualização poder usar a recarga outra vez.
- Acesso ao `sessionStorage` em `try/catch`; sem armazenamento, não recarrega.

---

## 11. Storybook

- `BaseEmptyState`: "Padrão", "Com ícone", "Com ações", "Como página inteira" (`as="h1"`).
- `MainLayout.stories.ts` (ALTERAR): troca as rotas fictícias da UI-03 pelas rotas reais (`appShellRoute`), com router em memória e usuário fictício. Stories novas: "Estoque em desenvolvimento", "Painel em desenvolvimento" (sem o botão de voltar) e "Página não encontrada", em desktop e celular.
- `@storybook/addon-a11y` sem violações.

---

## 12. Critérios de aceite

- [x] As seis rotas da §3 existem, filhas do `MainLayout`, com `meta.title` e `meta.nav` (ícone e `order`) conforme a tabela.
- [x] Cada módulo tem `routes.ts` e uma view própria em `features/<módulo>/`; o router central não lista rotas de módulo uma a uma.
- [x] Todas as views e o `MainLayout` são carregados sob demanda.
- [x] A sidebar mostra os seis itens na ordem do Figma, e o item ativo e o breadcrumb sempre coincidem com a rota aberta.
- [x] `/` leva ao Painel; após o login sem endereço de volta, o usuário chega ao Painel.
- [x] Sem sessão, qualquer rota da área interna leva ao login, e depois do login o usuário volta ao endereço pedido.
- [x] Cada módulo mostra "{Módulo} em desenvolvimento" num `<h1>`, com o ícone do módulo; todos, exceto o Painel, têm "Voltar ao Painel".
- [x] Endereço inexistente na área interna mostra "Página não encontrada" dentro do layout; `/login` e `/cadastro` continuam funcionando.
- [x] O título da aba muda a cada página ("Estoque · RistoApp").
- [x] A troca de página rola ao topo; voltar no navegador restaura a posição.
- [x] Falha ao carregar o arquivo de uma página provoca no máximo uma recarga por sessão.
- [x] `BaseEmptyState` exportado por `@/shared/components`, com story e teste.

## 13. Casos de teste

Com `vitest` e `@vue/test-utils` (Spec 09), router em memória com as rotas reais.

| #  | Peça | Cenário | Resultado esperado |
|----|------|---------|--------------------|
| 01 | Rotas | Todas as filhas com `meta.nav` | Seis rotas; cada uma com `name`, `meta.title`, `meta.nav.icon`; valores de `order` únicos |
| 02 | Rotas | Ordem pela `order` | Painel, Estoque, Movimentações, Contagem, Compras, Configurações |
| 03 | Rotas | Componentes das rotas | Todos são funções de import dinâmico (carregamento sob demanda) |
| 04 | `HOME_ROUTE_NAME` | Comparar com as rotas | Existe uma rota com esse nome, e ela tem `meta.nav` |
| 05 | Router | Navegar para `/` autenticado | Rota final é `painel` |
| 06 | Router | Navegar para `/estoque` sem sessão | Vai para o login com o endereço de volta (comportamento das Specs 10 e 12) |
| 07 | Router | Login concluído sem endereço de volta | Rota final é `painel` |
| 08 | Router | `/qualquer-coisa` autenticado | Rota `nao-encontrada`, dentro do `MainLayout` |
| 09 | Router | `/login` | Continua na tela de login (não cai na rota "não encontrada") |
| 10 | Router | Navegar para `/compras` | `document.title` é "Compras · RistoApp" |
| 11 | Router | `scrollBehavior` com e sem `savedPosition` | Devolve a posição salva ou `{ top: 0 }` |
| 12 | Router | Erro de import dinâmico, sem chave | Grava `ristoapp:chunk-reload` e chama `location.assign` com o destino |
| 13 | Router | Erro de import dinâmico, com chave | Não chama `location.assign` |
| 14 | `ModuleUnderConstruction` | Em `/estoque` | `<h1>` "Estoque em desenvolvimento"; link "Voltar ao Painel" leva a `painel` |
| 15 | `ModuleUnderConstruction` | Em `/painel` | `<h1>` "Painel em desenvolvimento"; sem ação de voltar |
| 16 | `NotFoundView` | Renderizar | `<h1>` "Página não encontrada" e ação de voltar ao Painel |
| 17 | `MainLayout` | Em `/movimentacoes` | Só "Movimentações" com `aria-current="page"`; breadcrumb "Início › Movimentações" |
| 18 | `MainLayout` | Em `/qualquer-coisa` | Nenhum item da sidebar ativo; breadcrumb "Início › Página não encontrada" |
| 19 | `BaseEmptyState` | `as="h1"` | Título em `<h1>` |
| 20 | `BaseEmptyState` | Com `icon` e slot `actions` | Ícone com `aria-hidden`; ações renderizadas abaixo do texto |