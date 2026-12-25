# Spec UI-03 — Layout principal (Light)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-09-29) — revisão 7 |
| Camada       | Frontend (Vue 3 + TypeScript + Tailwind 4) |
| Dependências | Spec UI-01 (componentes primitivos e tokens), Spec UI-02 (menu suspenso e `reka-ui`), Spec 12 (sessão do usuário autenticado), rota de logout existente |
| Bloqueia     | Spec NAV-01 (rotas dos módulos) e todas as telas internas do sistema |
| Referência   | Frames do Figma em [`LINKS.md`](../../../docs/components/figma/LINKS.md) (com `node-id`) — "Layout (Light)", "Aside - LeftSidebar (Light)", "Header - TopBar (Light)" e "GlobalFooter (Light)", todos em 1280 × 1024; símbolo `RistoAppIcon.svg` (o SVG, antes em `.agent/docs/auth/figma/logo/`, foi removido do repositório; ver [`figma/README.md` do `auth`](../../../docs/auth/figma/README.md)) |

**Revisões:**

- **Rev. 1 (símbolo e favicon):**
  - **D11 resolvido:** a sidebar recolhida mostra o `BrandLogo variant="mark"` (UI-01 Rev. 6).
  - Favicon e ícones do navegador entram na §10.14: `favicon.svg`, `favicon.ico` (16, 32, 48 px) e `apple-touch-icon.png` (180 px), em `frontend/public/`, ligados no `index.html`.
  - O favicon SVG tem um disco branco atrás do desenho (colher e arcos vazados ficam brancos em qualquer cor de aba).
- **Rev. 2:** os frames do Figma ficam em `.agent/docs/components/figma/` (não em `docs/layout/figma/`).
- **Rev. 3 (Etapa 0):**
  - **Logout (§10.12):** não havia rota de logout, só a ação `auth.logout()`. Passa a existir `/sair` (nome `logout`) em `features/auth/route.ts`, sem tela: o `beforeEnter` chama `auth.logout()` e leva ao login. Tem `meta: { public: true }` (senão `/sair` sem sessão iria ao login com volta para `/sair`, desconectando ao entrar). `LOGOUT_ROUTE_NAME = 'logout'` fica em `shared/layout/MainLayout/navigation.ts`, ao lado de `HOME_ROUTE_NAME`, e a rota de `auth` o importa (`shared/` não importa de `features/`, `rules/frontend-architecture.md` §3.2). O item "Sair" segue com `to` (caso 28). Arquivos a mais: `features/auth/route.ts` e `route.test.ts`.
  - **Usuário atual (§10.9):** `use-current-user.ts` não lê a store de `auth`; declara `CURRENT_USER` (`InjectionKey<ComputedRef<CurrentUser | null>>`) e `useCurrentUser()`. O `main.ts` faz `app.provide(CURRENT_USER, computed(...))` a partir da sessão, com `role: null`; testes e stories fornecem usuário fictício por `provide`. Ponto único de mudança do cargo: o `computed` do `main.ts` (`TODO(cargos)`). Arquivo a mais: `main.ts`.
  - **Medidas do Figma pelo MCP** (frame `201:2`, blocos `201:3`, `201:300`, `201:90`), que substituem as estimadas da §3.1:
    - Texto da navegação e do breadcrumb em **14/20 px** (`text-sm`); **o token `text-nav` e a D12 deixam de existir**.
    - 14 px entre ícone e texto (`gap-3.5`); 6 px entre itens (`gap-1.5`); margem interna do item 14 px (`px-3.5` + borda de 1 px, transparente fora do ativo).
    - Links do footer em 12 px (o `BaseLink` ganha `size="xs"`, `text-xs`, junto com a variante `subtle`).
    - Iniciais do avatar em **bold** e `#334155` (token novo `avatar-text`); cargo/e-mail do cartão em `font-medium`.
    - Mantidos: itens de 44 px (D3), sino sem ponto (D8), footer sem "Servidor Online" (D9) e com 11 px em `text-muted` (D4).
  - **Destinos do footer:** "Termos" e "Ajuda" leem `VITE_TERMS_URL` e `VITE_SUPPORT_URL` (como as Specs 10 e 11), sem importar de `features/auth`. Sem o endereço, o link não aparece.
- **Rev. 4:**
  - Composables em camelCase (`useSidebar.ts`, `useNavigation.ts`, `useCurrentUser.ts`, `rules/frontend-architecture.md` §4): onde a spec diz `use-*.ts`, leia-se o camelCase.
  - **Hover dos itens (D5):** o destaque do menu suspenso (UI-02 Rev. 4): fundo `highlight` (`primary` a 8%), borda `highlight-border` (`primary` a 20%), texto e ícone em `brand` (4,86:1), no lugar de `surface` a 60% e texto `text`. Vale para sidebar e gaveta. O item ativo não muda (fundo branco, borda `border/60`, texto `primary`). Cursor `pointer` nos itens e botões.
- **Rev. 5 (cabeçalho da gaveta):**
  - O título visível fica numa faixa de 44 px no topo (`mt-4 h-11`, `truncate`) que reserva 64 px do lado do botão (`pr-16` pela esquerda, `pl-16` pela direita); o X fica centralizado nela (`top-4`, a 12 px da borda). Com `hideTitle` não há faixa e o X fica no mesmo lugar.
  - `BaseIconButton` ganha `hoverTone` (`neutral` padrão, `brand`): com `brand` o ícone fica em `brand` no hover; o X da gaveta usa `brand` (variante do componente, não classe de cor de fora, UI-01 R7).
- **Rev. 6 (implementação das partes 3c e 3d):**
  - **Rota `/sair`:** o `watch` da guarda (Spec 12) disparava durante a navegação para `/sair` e podia terminar em `/login?redirect=<página deixada>`. A guarda guarda a navegação pendente e o `watch` não interfere quando ela vai a rota pública. Testes novos em `features/auth/route.test.ts` (incluindo logout lento).
  - **Foco por teclado:** itens não ativos usam o destaque do hover; o ativo mantém o anel neutro da UI-01 (D7).
  - **Cartão recolhido:** avatar num `span` com `role="img"`, `tabindex="0"` e `aria-label` com o nome.
  - **Fundo da gaveta:** `BaseDrawer` não tem prop de fundo; `AppSidebarDrawer` põe o conteúdo num bloco `bg-sidebar`.
  - **Avatar do header:** o grupo da direita tem `-mr-1.5` (avatar de 32 px a 32 px da margem, x 1216, como no Figma).
  - **Stories:** rotas fictícias em `/app/...`, definidas no arquivo até a NAV-01; telas 1280 × 1024, 768 × 1024 e 375 × 812; `play` abre gaveta e menu. Axe sem violações nas 10 stories, com as regras de página (exceto `region`).
  - **Fidelidade medida (1280 × 1024):** sidebar 256 px `#EDF0F2`; logotipo em (45, 76) 166 × 40; primeiro item em (24, 174) 207 × 44, ícone em x 39 e texto em x 73; cartão em (16, 935) 223 × 73; header 64 px; footer 48 px; avatar em (1216, 16). Recolhida: 72 px, símbolo 32 × 32 em y 80, itens em y 174. Tablet: gaveta de 256 px, foco no primeiro item. Celular: header só com o título, footer empilhado, gaveta ≤ 85%, sem rolagem horizontal.
  - **Testes:** casos 16 e 19–33 em `MainLayout.test.ts`, com o componente dentro de um `BaseTooltipProvider`; o caso 22 foca o botão de menu antes de abrir a gaveta (sem isso a devolução de foco não era exercitada). Movimento reduzido conferido pelas classes `motion-reduce:`; o teste com a preferência no sistema fica no roteiro manual da Etapa 5.
- **Rev. 7 (itens por cargo, [Team 04](../../team/completed/SPEC-04-FRONT-LIST-TEAM.md)):** `CurrentUser` ganha `accessRole`, preenchido pelo `main.ts` com o cargo da sessão; `useNavigation.ts` esconde os itens cuja rota declara `meta.roles` sem esse cargo (sem sessão, nenhum).
- **Rev. 8 (UI-06):** `BaseDrawer` ganha `variant` (`nav` padrão, `panel`), largura `lg` (460 px), `description` (por `aria-describedby`) e slot `footer` fixo fora do corpo rolável.
- **Rev. 9 (2026-11-20):** só a lista de opções da barra lateral rola; logo e cartão do usuário (ou do aparelho) ficam fixos (`AppSidebarContent`, área `data-part="sidebar-scroll"`; o `aside` não rola mais inteiro). A rolagem tem barra fina e arredondada, visível com o mouse ou o foco do teclado (`.sidebar-scroll` em `style.css`), e esmaece a borda de cima ou de baixo só quando há itens escondidos. Vale também para a gaveta (< 1024 px).

---

## 1. Objetivo

Criar a moldura das telas internas: sidebar de navegação, header, footer e a área de conteúdo. Uma tela interna só precisa ser rota filha do `MainLayout`: a sidebar marca o item ativo, o header mostra o caminho e o usuário acessa o menu com "Sair", em qualquer tamanho de tela.

## 2. Escopo

**Dentro:** tokens novos da área interna; cinco primitivos em `shared/components/` (`BaseAvatar`, `BaseIconButton`, `BaseBreadcrumb`, `BaseTooltip` com `BaseTooltipProvider`, `BaseDrawer`); variante `subtle` do `BaseLink`; `MainLayout` e partes em `shared/layout/MainLayout/` (sidebar fixa, recolhida e em gaveta, header, menu do usuário, footer); o **contrato de navegação** (`meta` das rotas e o composable); comportamento responsivo em três faixas; favicon e ícone do iPhone/iPad (Rev. 1); stories, testes e acessibilidade.

**Fora:** as rotas dos seis módulos, a tela "em desenvolvimento" e a ligação ao router (NAV-01; esta spec testa com rotas fictícias); notificações (sino desabilitado) e estado do servidor (removido); troca de tema funcionando e tema escuro; layout específico de celular (usa a gaveta do tablet, decisão do usuário); cargos (campo preparado, mostra o e-mail até existir o módulo, §10.9); permissões por perfil na navegação (todos veem tudo; ver Rev. 7).

---

## 3. Inventário: o que o Figma mostra

Logotipo `BrandLogo lg`; símbolo `BrandLogo variant="mark"` (sidebar recolhida; favicon §10.14); seis itens (Painel, Estoque, Movimentações, Contagem, Compras, Configurações) e item ativo em cartão branco com texto vermelho `AppSidebarNav`; cartão do usuário (avatar com iniciais, nome, cargo) `AppSidebarUserCard` + `BaseAvatar`; "Início > Configurações" `BaseBreadcrumb`; sino com ponto vermelho `BaseIconButton` (desabilitado, sem ponto; D8); círculo vermelho com ícone de usuário `BaseIconButton` + `BaseAvatar` + `AppUserMenu` (UI-02); texto do footer `AppFooter` (encurtado; D4); "Termos", "Ajuda" `BaseLink subtle`; "Servidor Online" removido. Não desenhados: botão de recolher/abrir menu (`BaseIconButton`), sidebar recolhida (`AppSidebar collapsed` + `BaseTooltip`) e gaveta abaixo de 1024 px (`BaseDrawer`).

### 3.1. Medidas extraídas do Figma (1280 × 1024)

Margem de ± 1 px (texto medido pela altura das maiúsculas no SVG; ver Rev. 3 para as medidas finais pelo MCP).

| Medida | Figma | Implementação |
|--------|-------|---------------|
| Largura da sidebar | 256 px, borda direita `slate-200` a 80% | `w-64`, `border-r border-border/80` |
| Fundo da sidebar | `#EDF0F2` | token `sidebar` |
| Fundo da área de conteúdo | `#F8F9FA` | token `app-background` |
| Logotipo | 166 × 40 px, centralizado, topo a 76 px | `BrandLogo size="lg"`, `pt-19` |
| Símbolo dentro do logotipo | 32 × 32 px, de 79 a 111 px do topo | Recolhida: `BrandLogo variant="mark" size="md"` na mesma linha de 40 px, centralizado na faixa de 72 px |
| Logotipo → navegação | 58 px | `pb-14.5` |
| Margem lateral da navegação | 24 px | `px-6` |
| Item de navegação | 207 × 42 px, raio 12 px, ícone a 16 px da borda, 12 px entre ícone e texto | `h-11` (D3), `rounded-xl`, `px-4`, `gap-3` (ajustado na Rev. 3) |
| Ícone da navegação | 20 px | `size-5` |
| Texto da navegação e do breadcrumb | ~15 px | `text-nav` (D12; **substituído na Rev. 3 por 14/20 px**) |
| Item ativo | Fundo branco, borda `slate-200` a 60%, sombra `0 1px 2px` a 5% | `bg-surface border-border/60 shadow-field` |
| Cartão do usuário | 223 × 73 px, raio 16 px, margem 16 px, fundo branco a 60%, só borda superior | `mx-4 mb-4 rounded-2xl bg-surface/60 border-t border-border/80` (D6) |
| Avatar do cartão | 40 px, fundo `slate-200`, anel branco de 2 px, iniciais em 14 px | `BaseAvatar size="md" ring` |
| Altura do header | 64 px, borda inferior `slate-200` a 80% | `h-16`, `border-b border-border/80` |
| Margem lateral do header e do footer | 32 px | `px-8` no desktop |
| Avatar do header | 32 px, `#DC2626`, anel `#FEE2E2` de 2 px | `BaseAvatar size="sm" tone="brand" ring` |
| Sino ↔ avatar | 16 px | `gap-2` entre botões de 44 px |
| Altura do footer | 48 px + borda superior `slate-200` | `min-h-12`, `border-t border-border` |
| Texto do footer | ~10 px, maiúsculas, `slate-400` | `text-2xs uppercase tracking-widest text-muted` (D4) |
| Links do footer | 13 px, `slate-500`, 20 px entre eles | `BaseLink variant="subtle" size="sm"` (12 px, `size="xs"`, na Rev. 3), `gap-5` |

---

## 4. Recomendações

- **R1** Sidebar e breadcrumb leem a mesma fonte, o `meta` das rotas (acaba com a incoerência do mockup: breadcrumb em "Configurações", item ativo em "Painel"). Módulo novo = rota nova com `meta`, sem tocar no layout.
- **R2** Primitivos em `shared/components/` (avatar, botão de ícone, breadcrumb, dica, gaveta); peças da sidebar e do header em `shared/layout/`. Só `shared/components/` importa `reka-ui`.
- **R3** Gaveta e dica sobre a Reka UI (`Dialog` e `Tooltip`): a gaveta usa o `Dialog` porque o `Drawer` da Reka ainda está em alfa.
- **R4** Uma instância da navegação por vez: no desktop só a sidebar fixa, abaixo de 1024 px só a gaveta (`v-if`, não `v-show`), para não duplicar leitura e ids.
- **R5** Estado do layout num composable (`useSidebar`) por `provide`/`inject`.
- **R6** A preferência "recolhida" fica no `localStorage` (preferência do aparelho).
- **R7** Foco movido para o conteúdo a cada navegação (numa SPA a troca de página não move o foco).
- **R8** Sem biblioteca para detectar o tamanho da tela: `matchMedia` nativo no `useSidebar` (`min-width: 64rem`).

## 5. Dependências novas

Nenhuma (`reka-ui` veio na UI-02; ícones do `@lucide/vue`). Ícones: `LayoutGrid`, `Box`, `ArrowLeftRight`, `ClipboardList`, `ShoppingCart`, `Settings` (itens, usados pela NAV-01 no `meta`); `PanelLeftClose`, `PanelLeftOpen` (recolher/expandir); `Menu`, `X` (gaveta); `ChevronRight` (breadcrumb); `Bell`, `User`, `LogOut`, `Sun`, `Moon`, `Monitor` (header e menu do usuário).

## 6. Estrutura de arquivos

```
frontend/
├── index.html                                # ALTERAR — ícones da §10.14
└── public/{favicon.svg, favicon.ico, apple-touch-icon.png}   # CRIAR (Rev. 1)
frontend/src/
├── shared/
│   ├── assets/style.css                      # ALTERAR — tokens da §7
│   ├── components/
│   │   ├── index.ts, index.test.ts           # ALTERAR — exportar os primitivos; exceções de raiz (§10.4, §10.5)
│   │   ├── BaseLink/BaseLink.vue             # ALTERAR — variante subtle (§10.6)
│   │   ├── BaseAvatar/ (BaseAvatar.vue, initials.ts com getInitials() testada à parte, .stories.ts, .test.ts)
│   │   ├── BaseIconButton/, BaseBreadcrumb/, BaseDrawer/
│   │   └── BaseTooltip/ (BaseTooltip.vue, BaseTooltipProvider.vue, .stories.ts, .test.ts)
│   └── layout/MainLayout/
│       ├── MainLayout.vue                    # moldura: sidebar + header + conteúdo + footer
│       ├── AppSidebar.vue, AppSidebarDrawer.vue, AppSidebarContent.vue (logotipo + navegação + cartão), AppSidebarNav.vue, AppSidebarUserCard.vue
│       ├── AppHeader.vue, AppUserMenu.vue (composição do BaseDropdownMenu), AppFooter.vue
│       ├── use-sidebar.ts, use-navigation.ts, use-current-user.ts   # camelCase na Rev. 4
│       ├── navigation.ts                     # tipos do meta das rotas + HOME_ROUTE_NAME (+ LOGOUT_ROUTE_NAME, Rev. 3)
│       └── MainLayout.stories.ts, MainLayout.test.ts
frontend/src/features/auth/route.ts, route.test.ts   # ALTERAR (Rev. 3)
frontend/src/main.ts                                 # ALTERAR (Rev. 3)
```

As peças do layout ficam numa pasta com uma story e um teste só. Os testes dos composables ficam no `MainLayout.test.ts`, em blocos `describe` próprios.

---

## 7. Tokens de design — `shared/assets/style.css`

`:root`: `--rs-app-background: #f8f9fa` (área de conteúdo; `--rs-background` segue como fundo das telas públicas, D1); `--rs-sidebar: #edf0f2`; `--rs-surface-strong: #e2e8f0` (avatar neutro, slate-200); `--rs-primary-ring: #fee2e2` (anel do avatar vermelho, red-100); `--rs-overlay: rgb(15 23 42 / 0.4)` (fundo escurecido da gaveta). Expostos por `@theme inline` como `app-background`, `sidebar`, `surface-strong`, `primary-ring`, `overlay`. Rev. 3 acrescenta `avatar-text` (`#334155`).

`@theme`: `--text-nav: 0.9375rem` com `--text-nav--line-height: 1.5rem` (**deixa de existir na Rev. 3**); animações `--animate-drawer-in: drawer-in 200ms ease-out`, `drawer-out 160ms ease-in`, `overlay-in 200ms ease-out`, `overlay-out 160ms ease-in` (`@keyframes`: `drawer-in/out` com `translateX(-100%) ↔ 0`; `overlay-in/out` com `opacity 0 ↔ 1`). A gaveta do lado direito usa `drawer-right-in`/`drawer-right-out` com `translateX(100%)`. Sombras e raios: nenhum novo (item ativo `shadow-field`, gaveta `shadow-popover`).

### 7.1. Camadas (`z-index`)

Header `z-20` (fixo no topo); sidebar fixa `z-30` (acima do header, para a sombra dos itens não ser cortada); gaveta e fundo escurecido `z-40`; menu suspenso e dicas `z-50` (acima da gaveta); link "Pular para o conteúdo" `z-60`.

---

## 8. Convenções

Valem as da §8 da UI-01 e da UI-02. Além delas:

| Faixa | Largura | Navegação | Header | Espaçamento lateral |
|-------|---------|-----------|--------|---------------------|
| Celular | < 640 px | Gaveta | Botão de menu + **título da página** | `px-4` (16 px) |
| Tablet | 640–1023 px | Gaveta | Botão de menu + breadcrumb completo | `sm:px-6` (24 px) |
| Desktop | ≥ 1024 px | Sidebar fixa, expandida (256 px) ou recolhida (72 px) | Botão de recolher + breadcrumb completo | `lg:px-8` (32 px) |

- **Rolagem:** a página rola; o header fica preso ao topo (`sticky`); a sidebar fixa ocupa a altura da tela (`sticky top-0 h-dvh`) com rolagem própria (`h-dvh`, não `h-screen`, por causa da barra de endereço do celular; ver Rev. 9).
- **Movimento:** transições desligadas com `prefers-reduced-motion` (`motion-reduce:transition-none`, `motion-reduce:animate-none`).
- **Landmarks:** `<aside aria-label="Menu lateral">` com `<nav aria-label="Principal">`, `<header>`, `<main id="conteudo">`, `<footer>`; um único `<main>` e uma única navegação principal (R4).

## 9. Divergências do Figma e decisões

| # | Divergência | Decisão adotada |
|---|-------------|-----------------|
| D1 | Fundo `#F8F9FA` vs `--rs-background` (`#F8FAFC`) | **Valor do Figma** (decisão do usuário) no token novo `app-background`; `--rs-background` não muda (login e cadastro já aprovados) |
| D2 | Breadcrumb "Configurações" e item ativo "Painel" no mockup | Mockup ilustrativo; os dois saem da mesma rota (R1) |
| D3 | Item de navegação 42 px | **44 px** (`h-11`), área de toque mínima |
| D4 | Texto do footer longo em 10 px, `slate-400`: 2,56:1 | Só "RISTOAPP MANAGEMENT SYSTEM © {ano}" (decisão do usuário), **11 px** (`text-2xs`), **`text-muted`** (4,76:1); o ano vem da data atual |
| D5 | Estados da navegação não desenhados | Hover: fundo `surface` a 60% e texto `text` (**substituído na Rev. 4**). Foco: o neutro da UI-01 (D7). O ativo é reconhecível sem cor: fundo branco, semibold e `aria-current="page"` |
| D6 | Cartão do usuário com `backdrop-filter: blur(4px)` e só a borda superior | **Sem desfoque** (sem efeito sobre fundo liso, custa desempenho); borda só em cima mantida |
| D7 | Usuário aparece duas vezes (cartão e avatar do header) | **Cartão informativo** (não clicável); **avatar do header abre o menu**; no celular e tablet o cartão aparece na gaveta |
| D8 | Sino com ponto vermelho sem módulo de notificações | **Desabilitado e sem ponto** (decisão do usuário); focável, nome "Notificações (em breve)" e dica (mesmo motivo da D2 da UI-02) |
| D9 | "Servidor Online" | **Removido** (decisão do usuário) |
| D10 | Sidebar recolhida, gaveta e botões de controle não desenhados | Definidos nesta spec (§10.10 a §10.12); **validar com o design** pelas stories |
| D11 | Sem versão só-símbolo do logotipo | **Resolvido na Rev. 1** (`BrandLogo variant="mark"`) |
| D12 | Texto da navegação e do breadcrumb ~15 px | Token `text-nav` (15 px); **deixa de existir na Rev. 3** |
| D13 | Avatar do header com ícone, cartão com iniciais | Mantido como no Figma (o avatar do header é um botão; o ícone leva à conta) |
| D14 | Margens da sidebar: navegação a 24 px, cartão a 16 px | Mantidas como no Figma |
| D15 | Botão de recolher antes do breadcrumb (Figma: breadcrumb a 32 px da borda) | O breadcrumb começa depois do botão (44 px + 12 px de espaço), mesma posição do botão de menu no tablet |

---

## 10. Especificação

Ordem: tokens → `BaseAvatar` → `BaseIconButton` → `BaseTooltip` → `BaseBreadcrumb` → `BaseDrawer` → `BaseLink subtle` → `navigation.ts` e `use-navigation.ts` → `use-sidebar.ts` → `use-current-user.ts` → `AppSidebarNav` → `AppSidebarUserCard` → `AppSidebarContent` → `AppSidebar` e `AppSidebarDrawer` → `AppUserMenu` → `AppHeader` → `AppFooter` → `MainLayout` → stories → testes.

### 10.1. `BaseAvatar`

- Props: `name` (gera as iniciais); `icon` (padrão `User`, mostrado sem `name` ou se passado); `size` (`sm`|`md`, padrão `md`; 32 e 40 px); `tone` (`neutral`|`brand`, padrão `neutral`): `neutral` fundo `surface-strong`, conteúdo `text-body`; `brand` fundo `primary`, conteúdo branco; `ring` (anel de 2 px: branco no `neutral`, `primary-ring` no `brand`).
- Círculo (`rounded-full`), iniciais `font-semibold` (14 px `md`, 12 px `sm`), ícone de 16 px (iniciais em bold e `avatar-text` na Rev. 3).
- **Iniciais (`initials.ts`):** primeira letra da primeira e da última palavra, em maiúsculas: "Carlos André" → "CA"; "Maria da Silva" → "MS"; "Carlos" → "C"; vazio ou só espaços → ícone; acentos preservados ("Ágata Luz" → "ÁL").
- Decorativo (`aria-hidden="true"`). Foto do usuário fora do escopo (prop `src` numa revisão futura).

### 10.2. `BaseIconButton`

Botão só com ícone (header: menu, recolher, sino, avatar; gaveta: fechar).

- Props: `label` (**obrigatório**, nome acessível e texto da dica); `icon` (20 px, opcional se usar o slot `default`); `shape` (`rounded`|`circle`, padrão `rounded`: `rounded-xl`/`rounded-full`); `disabled`; `tooltip` (padrão `true`, mostra o `label` numa `BaseTooltip` ao passar o mouse ou focar); `hoverTone` (Rev. 5). Slot `default` substitui o ícone (ex.: `BaseAvatar`).
- 44 × 44 px (`size-11`), `type="button"`, ícone `text-muted`; hover `bg-surface-subtle` e ícone `text-text`; foco neutro da UI-01.
- **Desabilitado com `aria-disabled`, não `disabled` nativo:** botão só de ícone não tem texto que explique o motivo; focável, mostra a dica ("Notificações (em breve)") e o leitor anuncia nome e estado. Clique ignorado, `cursor-not-allowed`, opacidade 60% (mesma lógica da D2 da UI-02).
- Gatilho do menu (UI-02): um único `<button>` raiz que repassa atributos e `ref` (exigência do `as-child`); com a `BaseTooltip` a raiz continua o `<button>` (a dica é teleportada).
- Nome e dica iguais: com `tooltip` ativo o botão passa `decorative` à `BaseTooltip` (§10.4) para não ler o nome duas vezes. **Conferir na implementação**; se a Reka não permitir, a leitura dupla é aceita.

### 10.3. `BaseBreadcrumb`

- Props: `items` (`BreadcrumbItem[]`, do mais geral ao atual; `{ label: string; to?: RouteLocationRaw }`, `to` ausente no atual); `compact` (padrão `false`, abaixo de 640 px mostra só o atual).
- `<nav aria-label="Caminho de navegação">` com `<ol>`/`<li>`. Anteriores: `RouterLink` em `text-nav text-muted`, sem sublinhado; hover `text-text` e sublinhado (não usa `BaseLink`: nenhuma variante tem esse visual). Atual: `<span aria-current="page">` em `text-nav font-semibold text-text`, sem link, `truncate` com o nome completo no `title`. Separador: `ChevronRight` de 16 px em `text-placeholder`, `aria-hidden`, `gap-2`.
- `compact`: abaixo de 640 px os anteriores e separadores ficam ocultos (`max-sm:hidden`) e o atual vira o título da página.

### 10.4. `BaseTooltip` e `BaseTooltipProvider`

Dica curta (`TooltipRoot`, `TooltipTrigger` `as-child`, `TooltipPortal`, `TooltipContent` da Reka).

- Props: `text` (obrigatório); `side` (`top`|`right`|`bottom`|`left`, padrão `bottom`); `disabled` (padrão `false`, usado na sidebar expandida); `decorative` (padrão `false`, a dica repete o nome do elemento: sem `aria-describedby`, §10.2). Slot `default`: um único elemento focável.
- Visual: fundo `text`, texto `surface`, `text-xs font-medium`, `px-2 py-1`, `rounded-md`, `shadow-popover`, 8 px de distância, `z-50`. Aparece com hover (300 ms) e foco do teclado (imediato); some com `Esc`, ao tirar mouse ou foco. Em telas de toque não aparece (nada depende da dica).
- **`BaseTooltipProvider`:** exigido pela Reka; o `MainLayout` usa um só, `delay-duration="300"` e `skip-delay-duration="300"` (as dicas vizinhas da sidebar recolhida aparecem sem espera).
- Nenhum dos dois tem elemento raiz próprio (a dica é teleportada): o `index.test.ts` registra as exceções.

### 10.5. `BaseDrawer`

Painel lateral modal (`DialogRoot`, `DialogPortal`, `DialogOverlay`, `DialogContent`, `DialogTitle`, `DialogClose`).

- Props: `v-model:open` (padrão `false`); `title` (obrigatório, nome acessível); `hideTitle` (`sr-only`); `side` (`left`|`right`, padrão `left`); `width` (`sm`|`md`, padrão `sm`; 256 ou 320 px, máximo 85% da tela, `max-w-[85vw]`); `closeLabel` (padrão `'Fechar'`); `variant`, `lg`, `description`, slot `footer` (Rev. 8). Slot `default`. Evento `close-auto-focus`, repassado da Reka (com `preventDefault()` quem usa decide o foco, §10.13).
- Fundo `bg-overlay` em tela cheia; painel `h-dvh`, fundo `surface`, `shadow-popover`, `z-40`; animações `drawer-in/out` e `overlay-in/out`. Fechar: `BaseIconButton` com `X` no canto superior do lado oposto à borda (Rev. 5).
- Comportamento (Reka): foco preso, rolagem da página travada, fecha com `Esc`, clique no fundo e botão de fechar, devolve o foco a quem abriu; foco inicial no primeiro focável.

### 10.6. `BaseLink` — variante `subtle` (ALTERAR)

`subtle`: texto `text-muted`, sem sublinhado; hover `text-text` e sublinhado. Para links fora de texto corrido em áreas secundárias (footer). Não fere a regra da UI-01 (que vale para links dentro de frase, que seguem `inline`). `size="xs"` na Rev. 3.

### 10.7. Contrato de navegação — `navigation.ts`

A sidebar e o breadcrumb leem o `meta` das rotas (R1); a NAV-01 cria as rotas. Em `vue-router` (`RouteMeta`): `title?: string` (breadcrumb, título no celular, texto do item); `nav?: { icon: Component; order: number }` (presente = aparece na sidebar; `order` crescente). Constante `HOME_ROUTE_NAME = 'painel'` (rota do Painel; "Início" leva a ela; nome confirmado pela NAV-01). `meta.roles` na Rev. 7.

### 10.8. `use-navigation.ts`

| Retorno | Tipo | Regra |
|---------|------|-------|
| `items` | `ComputedRef<NavItem[]>` | Rotas com `meta.nav` e `name`, em ordem de `meta.nav.order`; item: `{ name, label: meta.title, icon, to: { name } }` |
| `activeName` | `ComputedRef<string \| undefined>` | Do registro mais específico ao mais geral em `route.matched`, o primeiro com `meta.nav` (`/estoque/itens/42` mantém "Estoque" ativo) |
| `breadcrumb` | `ComputedRef<BreadcrumbItem[]>` | Regras abaixo |
| `pageTitle` | `ComputedRef<string>` | `label` do último item do breadcrumb |

**Breadcrumb:** na rota `HOME_ROUTE_NAME` só `[{ label: 'Início' }]` (decisão do usuário); nas outras, `Início` (com `to` para `HOME_ROUTE_NAME`) e cada registro de `route.matched` com `meta.title`, do geral ao específico; o último sem `to` (`/estoque` → "Início › Estoque"). Rota sem `meta.title` não aparece; se nenhuma tiver, fica só "Início" (sem link) e um aviso no console em desenvolvimento.

### 10.9. `use-current-user.ts`

Adaptador entre a sessão (Spec 12) e o layout (nenhuma peça lê a sessão direto). `CurrentUser`: `name: string`, `email: string`, `role: string | null` (cargo, ex. "Chef Executivo"), `accessRole` (Rev. 7). `role` sai **sempre `null`** por ora, com `// TODO(cargos): mapear o cargo quando o módulo for concluído` (ponto de mudança único; ver Rev. 3). Texto secundário (cartão e menu): `role ?? email` (decisão do usuário), cortado com reticências e texto completo no `title`. Sem nome na sessão, o nome exibido é o e-mail e o avatar mostra o ícone.

### 10.10. Sidebar — `AppSidebarContent`, `AppSidebarNav`, `AppSidebarUserCard`

`AppSidebarContent` recebe `collapsed: boolean` e monta logotipo, navegação e cartão do usuário (preso ao fim, `mt-auto`; só a navegação rola, Rev. 9).

- **Logotipo:** `BrandLogo size="lg"`, centralizado, `pt-19 pb-14.5`; não é link (o Painel é o primeiro item).
- **Recolhida:** `BrandLogo variant="mark" size="md"` (32 px) centralizado na faixa de 72 px, numa linha de 40 px com o mesmo `pt-19 pb-14.5` (símbolo na altura do "o"; itens não mudam de posição vertical). A troca logotipo/símbolo é imediata, acompanhando a transição de largura.
- **Navegação:** `<nav aria-label="Principal">` com `<ul>`, `px-6`, `gap-1`, um `RouterLink` por item de `useNavigation().items`.

| Estado | Visual |
|--------|--------|
| Padrão | `h-11 px-4 gap-3 rounded-xl border border-transparent`, texto `text-nav font-medium text-body`, ícone de 20 px `text-muted` (borda transparente evita o salto de 1 px no ativo) |
| Hover | Fundo `surface` a 60%, texto `text` (substituído na Rev. 4) |
| Ativo | Fundo `surface`, `border-border/60`, `shadow-field`, texto e ícone `primary`, `font-semibold`, `aria-current="page"` |
| Foco (teclado) | Foco neutro da UI-01 (D7); Rev. 6 para não ativos |

- **Recolhida (72 px):** `px-3`; itens de 48 × 44 px, ícone centralizado; texto no DOM como `sr-only` (nome acessível) e `BaseTooltip side="right"` com o texto; expandida, dica `disabled`.
- **Cartão (`AppSidebarUserCard`):** `mx-4 mb-4 p-4 rounded-2xl bg-surface/60 border-t border-border/80 flex items-center gap-3`; `BaseAvatar size="md" ring :name="user.name"`; nome `text-sm font-semibold text-text truncate`; linha secundária `text-xs text-muted truncate` (§10.9); não interativo (D7). Recolhida: só o avatar centralizado, sem fundo e borda, com `BaseTooltip side="right"` do nome; como a dica precisa de elemento focável, o avatar fica num `<span tabindex="0">` com `aria-label` igual ao nome (`role="img"`, Rev. 6).

### 10.11. `AppSidebar` (desktop) e `AppSidebarDrawer` (tablet e celular)

- **`AppSidebar`** (≥ 1024 px): `<aside aria-label="Menu lateral" id="menu-lateral">`, `sticky top-0 h-dvh`, `bg-sidebar border-r border-border/80`, `z-30`; `w-64` ou recolhida `w-18` (72 px), `transition-[width] duration-200`; o texto dos itens some junto (`opacity`) sem quebrar linha (`whitespace-nowrap overflow-hidden`).
- **`AppSidebarDrawer`** (< 1024 px): `BaseDrawer` com `title="Menu"` e `hideTitle`, `side="left"`, `width="sm"`, fundo `bg-sidebar`; conteúdo `AppSidebarContent` **sempre expandido**; fecha pelos comportamentos do `BaseDrawer` e quando a rota muda ou a tela passa a ≥ 1024 px.

### 10.12. `AppHeader`, `AppUserMenu` e `AppFooter`

**`AppHeader`:** `<header>`, `sticky top-0 z-20 h-16`, `bg-surface border-b border-border/80`, `px-4 sm:px-6 lg:px-8`, `flex items-center gap-3`.

| Posição | Elemento | Detalhe |
|---------|----------|---------|
| Esquerda | Botão da navegação | Desktop: `PanelLeftClose`/`PanelLeftOpen`, nome "Recolher menu"/"Expandir menu", `aria-expanded` (expandida = `true`), `aria-controls="menu-lateral"`. < 1024 px: `Menu`, nome "Abrir menu", `aria-expanded` com o estado da gaveta |
| Esquerda | `BaseBreadcrumb` | `compact`, de `useNavigation().breadcrumb`; `min-w-0 flex-1` (corta com reticências em vez de empurrar os botões) |
| Direita | Sino | `BaseIconButton` `Bell`, `label="Notificações (em breve)"`, `disabled` (D8) |
| Direita | Menu do usuário | `AppUserMenu` (grupo da direita com `-mr-1.5`, Rev. 6) |

**`AppUserMenu`** (composição da UI-02): `BaseDropdownMenu align="end" width="md"`; gatilho `BaseIconButton shape="circle"` com `label="Menu do usuário: {nome}"`, `:tooltip="false"` e `BaseAvatar size="sm" tone="brand" ring`; conteúdo, em ordem: cabeçalho informativo e não focável (`BaseAvatar size="md"` + nome `text-sm font-semibold truncate` + `secondary` `text-xs text-muted truncate` com `title`), `Separator`, `RadioGroup` "Tema" (`disabled`, `model-value="light"` fixo, selo `BaseBadge` "Em breve" no `aside`; itens Claro `Sun`, Escuro `Moon`, Sistema `Monitor`), `Separator`, `Item` "Sair" (`LogOut`, `to` = `{ name: LOGOUT_ROUTE_NAME }`).

- `secondary` é `role ?? email` (§10.9). O menu não chama a API de logout: quem faz isso é a rota `/sair` (Rev. 3).

**`AppFooter`:** `<footer>`, `min-h-12`, `bg-surface border-t border-border`, mesmo `px` do header, `flex flex-wrap items-center justify-between gap-x-5 gap-y-2 py-3`. Esquerda: `<p>` "RistoApp Management System © {ano}" escrito normalmente e em maiúsculas por CSS (`uppercase`), visual da D4. Direita: "Termos" e "Ajuda" (`BaseLink variant="subtle" size="sm"`) com os **mesmos destinos** de "Termos de uso" (Spec 11) e "Fale com o suporte" (Spec 10) (Rev. 3). Abaixo de 640 px os blocos empilham, centralizados.

### 10.13. `MainLayout` e `use-sidebar.ts`

**Estrutura:** `BaseTooltipProvider` > link "Pular para o conteúdo" (`href="#conteudo"`, `sr-only` até receber foco; primeiro focável da página; no canto superior esquerdo com `z-60`, fundo `surface`, borda, foco neutro) + `div.min-h-dvh.bg-app-background.lg:flex` com `AppSidebar` (`v-if="isDesktop"`) ou `AppSidebarDrawer` (`v-else`, `v-model:open="drawerOpen"`) e, ao lado, `div.flex.min-h-dvh.min-w-0.flex-1.flex-col` com `AppHeader`, `<main id="conteudo" tabindex="-1" class="flex-1 p-4 sm:p-6 lg:p-8 focus:outline-none">` com `RouterView`, e `AppFooter`. O footer fica no fim do fluxo (preso ao pé quando o conteúdo é curto, empurrado quando longo).

**`use-sidebar.ts`** (criado uma vez no `MainLayout`, por `provide`/`inject`, chave `SIDEBAR_CONTEXT`):

| Estado | Tipo | Regra |
|--------|------|-------|
| `isDesktop` | `Ref<boolean>` | `matchMedia('(min-width: 64rem)')`, atualizado pelo evento `change`; ouvinte removido ao desmontar |
| `collapsed` | `Ref<boolean>` | Lido de `localStorage['ristoapp:sidebar-collapsed']` ao iniciar e gravado a cada mudança, em `try/catch`; sem armazenamento vale `false` |
| `drawerOpen` | `Ref<boolean>` | Volta a `false` quando a rota muda e quando `isDesktop` passa a `true` |
| `toggle()` | `() => void` | Desktop: inverte `collapsed`; < 1024 px: abre a gaveta |

**Foco a cada navegação (R7):** num `router.afterEach` registrado pelo `MainLayout` (removido ao desmontar), quando o caminho muda e não na primeira carga, o foco vai para o `<main>` (`focus({ preventScroll: true })`) no próximo `tick`. Se a navegação veio da gaveta, o `MainLayout` cancela a devolução de foco dela (`close-auto-focus` com `preventDefault()`).

### 10.14. Favicon e ícones do navegador (Rev. 1)

Gerados a partir de `RistoAppIcon.svg` (o original de referência foi removido de `.agent/docs/auth/figma/logo/`; ver [`figma/README.md` do `auth`](../../../docs/auth/figma/README.md)), em `frontend/public/` (endereço fixo no `index.html`, fora do empacotador).

| Arquivo | Conteúdo | Para quê |
|---------|----------|----------|
| `favicon.svg` | Símbolo com disco branco (`r = 10,9`) e retângulo branco no cabo da colher atrás do desenho | Navegadores atuais, nítido em qualquer tamanho |
| `favicon.ico` | 16, 32 e 48 px, a partir do `favicon.svg` | Navegadores e ferramentas sem suporte a SVG |
| `apple-touch-icon.png` | 180 × 180 px, fundo branco, símbolo com 140 px centralizado | Atalho na tela inicial do iPhone e iPad (o iOS não aceita transparência) |

**Disco branco:** a colher e os arcos do original são vazados; numa aba escura se misturariam ao vermelho (2,2:1). O interior branco dá o mesmo desenho em abas claras e escuras, sem variante por tema. O `logo-mark.svg` da aplicação segue **sem** o disco (sempre sobre fundo claro).

**`index.html`** (`<head>`): `<link rel="icon" href="/favicon.ico" sizes="32x32" />`, `<link rel="icon" href="/favicon.svg" type="image/svg+xml" />`, `<link rel="apple-touch-icon" href="/apple-touch-icon.png" />`. O `sizes="32x32"` no `.ico` faz o Chrome preferir o SVG. Qualquer ícone anterior (`vite.svg`) é removido do `index.html` e de `public/`. Para regerar: renderizar o `favicon.svg` em 512 px transparente e reduzir para 16, 32 e 48 px num `.ico`; o `apple-touch-icon.png` com o símbolo em 140 px centralizado num quadro branco de 180 px.

---

## 11. Storybook

- **Primitivos:** `BaseAvatar` (iniciais, ícone, tamanhos, tons, anel), `BaseIconButton` (padrão, desabilitado, circular, com avatar), `BaseBreadcrumb` (um, dois, três níveis, nome longo, `compact`), `BaseTooltip` (quatro lados), `BaseDrawer` (esquerda, direita, larguras).
- **Layout (`MainLayout.stories.ts`)**, com router em memória, as seis rotas fictícias da NAV-01 e usuário fictício: "Desktop" (1280 × 1024, para comparar com o Figma), "Desktop — recolhida" (símbolo), "Tablet" (768 × 1024, gaveta aberta e fechada), "Celular" (375 × 812, gaveta aberta e fechada), "Usuário sem cargo" (e-mail), "Nome longo" (reticências), "Menu do usuário aberto".
- As stories com gaveta, menu ou dica aberta configuram o `@storybook/addon-a11y` para analisar o documento inteiro (UI-02 §12).

---

## 12. Critérios de aceite

- [x] Tokens da §7 no `style.css`; `--rs-background` sem alteração; nenhuma cor crua nos componentes.
- [x] `BaseAvatar`, `BaseIconButton`, `BaseBreadcrumb`, `BaseTooltip`, `BaseTooltipProvider` e `BaseDrawer` exportados por `@/shared/components`, com story e teste.
- [x] `BaseLink` com a variante `subtle`.
- [x] Nenhum arquivo de `shared/layout/` importa de `reka-ui` (regra de lint da UI-02).
- [x] Em 1280 × 1024, o layout bate com o Figma nas medidas da §3.1, exceto as divergências da §9.
- [x] A sidebar e o breadcrumb são calculados só a partir do `meta` das rotas; nenhum dos dois tem lista fixa de itens.
- [x] O item ativo tem `aria-current="page"` e continua ativo em rotas filhas do módulo.
- [x] No Painel, o breadcrumb mostra só "Início"; nos demais, "Início › Módulo", com "Início" levando ao Painel.
- [x] A partir de 1024 px: sidebar fixa, recolhível para 72 px, com dicas nos itens quando recolhida e a preferência mantida ao recarregar a página.
- [x] Abaixo de 1024 px: gaveta com foco preso, fechando com `Esc`, com clique fora, com o botão de fechar, ao escolher um item e ao passar para 1024 px ou mais.
- [x] Nunca existem duas navegações principais no DOM ao mesmo tempo.
- [x] Abaixo de 640 px, o header mostra só o título da página.
- [x] Sino desabilitado, focável, sem ponto vermelho, com o nome "Notificações (em breve)".
- [x] Menu do usuário com cabeçalho, tema desabilitado com "Em breve" e "Sair" levando à rota de logout existente.
- [x] Cartão e menu mostram o cargo quando existir e o e-mail enquanto não existir; o cargo depende só do `use-current-user.ts`.
- [x] Footer sem "Servidor Online", com o ano atual e o texto em `text-muted`.
- [x] Link "Pular para o conteúdo" funcionando; foco vai para o `<main>` a cada troca de página.
- [x] Sidebar recolhida mostra o símbolo (`BrandLogo variant="mark"`) na altura do "o" do logotipo, sem mudar a posição vertical dos itens (revisão 1).
- [x] `favicon.svg`, `favicon.ico` e `apple-touch-icon.png` em `frontend/public/`, ligados no `index.html`, sem ícones antigos (revisão 1). Feito na Etapa 1 do plano, junto com a UI-01 rev. 6 (caso 34 em `MainLayout.test.ts`).
- [x] Todas as áreas clicáveis com pelo menos 44 × 44 px.
- [x] Transições desligadas com `prefers-reduced-motion`.
- [x] `@storybook/addon-a11y` sem violações em todas as stories.

## 13. Casos de teste

Com `vitest` e `@vue/test-utils` (Spec 09), usando os complementos do jsdom da UI-02 (§11). O `matchMedia` é simulado por teste, para alternar entre desktop e tablet.

| #  | Peça | Cenário | Resultado esperado |
|----|------|---------|--------------------|
| 01 | `getInitials` | "Carlos André", "Maria da Silva", "Carlos", "  ", "Ágata Luz" | "CA", "MS", "C", vazio, "ÁL" |
| 02 | `BaseAvatar` | Sem `name` | Mostra o ícone; raiz com `aria-hidden="true"` |
| 03 | `BaseIconButton` | Padrão | `<button type="button">` com `aria-label` igual ao `label`; ícone `aria-hidden` |
| 04 | `BaseIconButton` | `disabled`, clique | `aria-disabled="true"`, sem atributo `disabled`, focável, nenhum `click` emitido |
| 05 | `BaseBreadcrumb` | Três itens | `<nav>` com `aria-label`, `<ol>` com três `<li>`; os dois primeiros são links; o último tem `aria-current="page"` e não é link |
| 06 | `BaseBreadcrumb` | Separadores | Dois ícones, com `aria-hidden` |
| 07 | `BaseTooltip` | Foco no gatilho | A dica aparece com o texto; `Esc` a esconde |
| 08 | `BaseTooltip` | `disabled` | A dica não aparece com foco nem hover |
| 09 | `BaseDrawer` | Aberto | `role="dialog"` com nome igual ao `title`; foco dentro do painel |
| 10 | `BaseDrawer` | `Esc` | `v-model:open` passa a `false` |
| 11 | `BaseLink` | `variant="subtle"` | Classes da variante; sem sublinhado fora do hover |
| 12 | `useNavigation` | Rotas fictícias fora de ordem | `items` em ordem de `meta.nav.order`; rotas sem `meta.nav` fora da lista |
| 13 | `useNavigation` | Rota filha de "Estoque" | `activeName` é o de "Estoque" |
| 14 | `useNavigation` | Na rota do Painel | `breadcrumb` é `[{ label: 'Início' }]` |
| 15 | `useNavigation` | Em "Estoque" | `breadcrumb` é "Início" (com `to` do Painel) + "Estoque" (sem `to`); `pageTitle` é "Estoque" |
| 16 | `AppSidebarNav` | Em "Compras" | Só o link de "Compras" tem `aria-current="page"` |
| 17 | `use-sidebar` | Alternar `collapsed` e remontar | O valor vem do `localStorage` |
| 18 | `use-sidebar` | `localStorage` lançando erro | `collapsed` é `false`, sem erro na tela |
| 19 | `MainLayout` | Desktop | `<aside>` presente, gaveta ausente; um único `nav[aria-label="Principal"]` |
| 20 | `MainLayout` | Desktop, clicar em "Recolher menu" | Sidebar recolhida; botão com nome "Expandir menu" e `aria-expanded="false"`; itens com dica |
| 21 | `MainLayout` | Tablet | Sem `<aside>` fixa; botão "Abrir menu"; ao clicar, a gaveta abre com a navegação |
| 22 | `MainLayout` | Tablet, escolher um item na gaveta | Rota muda, gaveta fecha, foco no `<main>` |
| 23 | `MainLayout` | Tablet com a gaveta aberta, simular 1024 px | Gaveta fecha e a sidebar fixa aparece |
| 24 | `MainLayout` | Navegar entre duas rotas | Foco no `<main id="conteudo">` |
| 25 | `MainLayout` | Primeira carga | Foco **não** é movido |
| 26 | `MainLayout` | Tab na página | O primeiro elemento focável é "Pular para o conteúdo", com `href="#conteudo"` |
| 27 | `AppHeader` | Sino | `aria-disabled="true"`, nome "Notificações (em breve)", nenhum ponto de notificação |
| 28 | `AppUserMenu` | Abrir | Cabeçalho com nome; grupo "Tema" com itens `aria-disabled`; item "Sair" com `href` da rota de logout |
| 29 | `AppSidebarUserCard` | Usuário com `role: null` | Mostra o e-mail |
| 30 | `AppSidebarUserCard` | Usuário com `role` preenchido | Mostra o cargo |
| 31 | `AppFooter` | Padrão | Ano atual no texto; links "Termos" e "Ajuda"; nenhum "Servidor Online" |
| 32 | `AppSidebarContent` | `collapsed` | Mostra o `BrandLogo` com `variant="mark"` (32 × 32) e não mostra o logotipo completo |
| 33 | `AppSidebarContent` | Expandida | Mostra o logotipo completo e não mostra o símbolo |
| 34 | `index.html` | Ler o arquivo | Contém os três `<link>` da §10.14 e nenhuma referência a `vite.svg` |
