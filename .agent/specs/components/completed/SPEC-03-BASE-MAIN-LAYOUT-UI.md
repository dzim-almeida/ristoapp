# Spec UI-03 — Layout principal (Light)

| Campo        | Valor                                                     |
|--------------|-----------------------------------------------------------|
| Status       | Concluída (2026-09-29) — revisão 7                        |
| Camada       | Frontend (Vue 3 + TypeScript + Tailwind 4)                |
| Dependências | Spec UI-01 (componentes primitivos e tokens), Spec UI-02 (menu suspenso e `reka-ui`), Spec 12 (sessão do usuário autenticado), rota de logout existente |
| Bloqueia     | Spec NAV-01 (rotas dos módulos) e todas as telas internas do sistema |
| Referência   | `.agent/docs/components/figma/` (links com `node-id` em `LINKS.md`) — "Layout (Light)", "Aside - LeftSidebar (Light)", "Header - TopBar (Light)" e "GlobalFooter (Light)", todos em 1280 × 1024; símbolo em `.agent/docs/auth/figma/logo/RistoAppIcon.svg` |

> **Revisão 7 (2026-10-01) — itens por cargo ([Team 04](../../team/completed/SPEC-04-FRONT-LIST-TEAM.md)):** o `CurrentUser` (`useCurrentUser.ts`) ganha `accessRole`, preenchido pelo `main.ts` com o cargo da sessão; o `useNavigation.ts` esconde os itens cuja rota declara `meta.roles` sem esse cargo (sem sessão, nenhum).

> **Revisão 6 (2026-09-29) — implementação das partes 3c e 3d:**
> (1) **Rota de logout:** `/sair` com `beforeEnter` que chama `auth.logout()` e vai ao login. Achado: o `watch` da guarda (Spec 12), que manda ao login quando a sessão cai, disparava durante a navegação para `/sair` e podia terminar em `/login?redirect=<página que o usuário deixou>`, dependendo de qual navegação acabasse por último. A guarda passa a guardar a navegação pendente e o `watch` não interfere quando ela vai para uma rota pública. Testes novos em `features/auth/route.test.ts` (incluindo logout lento).
> (2) **Foco por teclado na navegação:** itens não ativos usam o mesmo destaque do hover (revisão 4), pedido do usuário para o menu; o item ativo mantém o anel neutro da UI-01 (D7).
> (3) **Cartão recolhido:** o avatar fica num `span` com `role="img"`, `tabindex="0"` e `aria-label` com o nome (axe sem violações).
> (4) **Fundo da gaveta:** o `BaseDrawer` não tem prop de fundo; o `AppSidebarDrawer` põe o conteúdo num bloco `bg-sidebar` que ocupa o painel.
> (5) **Avatar do header:** o grupo da direita tem `-mr-1.5`, para o avatar de 32 px (centrado no botão de 44 px) ficar na margem de 32 px do Figma (medido: x 1216, igual ao Figma).
> (6) **Stories:** rotas fictícias em `/app/...` (o router do Storybook já tem `/`), definidas no próprio arquivo até a NAV-01 trazer as reais; tamanhos de tela 1280 × 1024, 768 × 1024 e 375 × 812 no arquivo; `play` abre a gaveta e o menu. Axe sem violações nas 10 stories, com as regras de página ligadas (exceto `region`).
> (7) **Fidelidade (1280 × 1024), medida no navegador:** sidebar 256 px `#EDF0F2`; logotipo em (45, 76), 166 × 40; primeiro item em (24, 174), 207 × 44, ícone em x 39 e texto em x 73; cartão em (16, 935), 223 × 73; header 64 px; footer 48 px; avatar em (1216, 16). Recolhida: 72 px, símbolo 32 × 32 em y 80, itens em y 174. Tablet: gaveta de 256 px, foco no primeiro item. Celular: header só com o título, footer empilhado, gaveta ≤ 85%, sem rolagem horizontal.
> (8) **Testes:** casos 16 e 19–33 em `MainLayout.test.ts`, com o componente dentro de um `BaseTooltipProvider`. O caso 22 foca o botão de menu antes de abrir a gaveta (uma mutação mostrou que, sem isso, a devolução de foco não era exercitada).
> (9) **Movimento reduzido:** conferido pelas classes `motion-reduce:`; o teste com a preferência do sistema fica no roteiro manual da Etapa 5 do plano.
>
> **Revisão 5 (2026-09-29) — cabeçalho da gaveta e botão de fechar (pedido do usuário):** (1) Na gaveta pela direita, o X (do lado oposto à borda da tela) ficava em cima do título, que também começa à esquerda; pela esquerda, o X não se alinhava ao título. Agora o título visível fica numa faixa de 44 px no topo (`mt-4 h-11`, com `truncate`), que reserva 64 px do lado do botão (`pr-16` pela esquerda, `pl-16` pela direita), e o X fica centralizado verticalmente nessa faixa (`top-4`, a 12 px da borda). Conferido no navegador: centros na mesma altura e sem sobreposição nos dois lados. Com `hideTitle` (a gaveta do menu), não há faixa e o X fica no mesmo lugar. (2) O `BaseIconButton` ganha a prop `hoverTone` (`neutral`, padrão, ou `brand`): com `brand`, o ícone fica em `brand` no hover. O X da gaveta usa `brand`. É uma variante do componente, e não uma classe de cor de fora (UI-01, R7).
>
> **Revisão 4 (2026-09-29) — decisões do usuário na implementação:**
> (1) **Nome dos composables:** `useSidebar.ts`, `useNavigation.ts` e `useCurrentUser.ts`, como pede `rules/frontend-architecture.md` §4 (e como o `useLogin.ts`). Onde esta spec diz `use-sidebar.ts`, `use-navigation.ts` e `use-current-user.ts`, leia-se o nome em camelCase.
> (2) **Hover dos itens de navegação (D5):** o mesmo destaque do menu suspenso (UI-02, revisão 4): fundo `highlight` (`primary` a 8%), borda `highlight-border` (`primary` a 20%) e texto e ícone em `brand` (4,86:1), no lugar de `surface` a 60% e texto `text`. Vale para a sidebar fixa e para a gaveta, que mostram o mesmo `AppSidebarNav`. O item ativo não muda (fundo branco, borda `border/60`, texto `primary`). Cursor `pointer` nos itens e botões (UI-02, revisão 4, item 4).
>
> **Revisão 3 (2026-09-29) — confirmações da Etapa 0 (decisões do usuário):**
> (1) **Logout (§10.12):** não existia rota de logout; o logout era só a ação `auth.logout()` da store. Passa a existir a rota `/sair` (nome `logout`) em `features/auth/route.ts`, sem tela: o `beforeEnter` chama `auth.logout()` e leva ao login. A rota tem `meta: { public: true }`, senão quem abrisse `/sair` sem sessão iria ao login com volta para `/sair` e seria desconectado ao entrar. A constante `LOGOUT_ROUTE_NAME = 'logout'` fica em `shared/layout/MainLayout/navigation.ts`, ao lado do `HOME_ROUTE_NAME`, e a rota de `auth` a importa: `shared/` não pode importar de `features/` (`rules/frontend-architecture.md` §3.2). O item "Sair" continua com `to` (caso 28 sem mudança). Arquivos afetados a mais: `features/auth/route.ts` e `route.test.ts`.
> (2) **Usuário atual (§10.9):** o `use-current-user.ts` não lê a store de `auth` (mesma regra §3.2). Ele declara a chave `CURRENT_USER` (`InjectionKey<ComputedRef<CurrentUser | null>>`) e o `useCurrentUser()`; o `main.ts` faz `app.provide(CURRENT_USER, computed(...))` a partir da sessão, com `role: null`. Testes e stories fornecem o usuário fictício por `provide`. O ponto de mudança do cargo continua sendo um só: o `computed` do `main.ts`, marcado com o `TODO(cargos)`. Arquivo afetado a mais: `main.ts`.
> (3) **Medidas do Figma pelo MCP** (frame `201:2`, blocos `201:3`, `201:300`, `201:90`), que substituem as estimadas pelo SVG na §3.1: texto da navegação e do breadcrumb em **14/20 px** (`text-sm`; o token `text-nav` e a D12 deixam de existir); **14 px** entre ícone e texto do item (`gap-3.5`); **6 px** entre itens (`gap-1.5`); margem interna do item de **14 px** (`px-3.5` + borda de 1 px, transparente fora do ativo); links do footer em **12 px** (o `BaseLink` ganha `size="xs"`, `text-xs`, junto com a variante `subtle`); iniciais do avatar em **bold** e `#334155` (slate-700, token novo `avatar-text`); cargo/e-mail do cartão em `font-medium`. Mantidos: altura de 44 px dos itens (D3), sino sem ponto (D8), footer sem "Servidor Online" (D9) e com 11 px em `text-muted` (D4).
> (4) **Destinos do footer (§10.12):** "Termos" e "Ajuda" leem as mesmas variáveis de ambiente das Specs 10 e 11 (`VITE_TERMS_URL`, `VITE_SUPPORT_URL`), sem importar as constantes de `features/auth`. Sem o endereço, o link não aparece, como nas telas de login e cadastro.
>
> **Revisão 2 (2026-09-29) — caminho das referências (usuário):** os frames do Figma ficam em `.agent/docs/components/figma/`, e não em `.agent/docs/layout/figma/` (pasta que não existe). Corrigido na linha "Referência".
>
> **Revisão 1 (2026-09-29) — símbolo do logotipo e favicon (aprovado pelo usuário):** o design entregou o símbolo do prato com a colher em SVG vetorial (32 × 32). (1) **D11 resolvido:** a sidebar recolhida mostra o `BrandLogo variant="mark"` (Spec UI-01, revisão 6) em vez da área vazia (§10.10). (2) **Favicon e ícones do navegador** entram nesta spec (§10.14), gerados a partir do mesmo símbolo: `favicon.svg`, `favicon.ico` (16, 32 e 48 px) e `apple-touch-icon.png` (180 px), em `frontend/public/`, ligados no `index.html`. (3) O favicon SVG tem um disco branco atrás do desenho: a colher e os arcos, que no original são vazados, ficam brancos em qualquer cor de aba, clara ou escura (§10.14).

> **Revisão 8 (2026-10-13) — UI-06:** `BaseDrawer` ganha `variant` (`nav` padrão, igual ao de antes; `panel`), largura `lg` (460 px), `description` (ligada por `aria-describedby`) e slot `footer` fixo fora do corpo rolável.

> **Revisão 9 (2026-11-20) — pedido do usuário:** na barra lateral, só a lista de opções rola: a logo e o cartão do usuário (ou do aparelho) ficam fixos (`AppSidebarContent`, área `data-part="sidebar-scroll"`; o `aside` deixou de rolar inteiro). A rolagem tem barra fina e arredondada, que aparece ao passar o mouse ou com o foco do teclado (`.sidebar-scroll` em `style.css`), e esmaece a borda de cima ou de baixo só quando há itens escondidos daquele lado. Vale também para a gaveta (abaixo de 1024 px).

---

## 1. Objetivo

Criar a moldura das telas internas do RistoApp: sidebar de navegação, header, footer e a área de conteúdo onde cada módulo é exibido. Depois desta spec, uma tela interna só precisa existir como rota filha do `MainLayout`: a sidebar marca o item ativo, o header mostra o caminho de navegação, e o usuário tem acesso ao menu com "Sair", em qualquer tamanho de tela.

## 2. Escopo

**Dentro do escopo**
- Tokens novos da área interna (fundo, sidebar, avatar, fundo escurecido da gaveta, tamanho de texto da navegação).
- Cinco componentes primitivos novos em `shared/components/`: `BaseAvatar`, `BaseIconButton`, `BaseBreadcrumb`, `BaseTooltip` (com `BaseTooltipProvider`) e `BaseDrawer`.
- Variante `subtle` no `BaseLink` (links do footer).
- O `MainLayout` e suas partes em `shared/layout/MainLayout/`: sidebar (fixa, recolhida e em gaveta), header, menu do usuário, footer.
- O **contrato de navegação**: os campos de `meta` das rotas que a sidebar e o breadcrumb leem, e o composable que os transforma em itens de menu e caminho de navegação.
- Comportamento responsivo em três faixas: celular, tablet e desktop.
- Favicon e ícone da tela inicial do iPhone e iPad, a partir do símbolo do logotipo (revisão 1).
- Stories, testes unitários e verificação de acessibilidade.

**Fora do escopo**
- As rotas dos seis módulos, a tela "em desenvolvimento" e a ligação do `MainLayout` ao router da aplicação (Spec NAV-01). Esta spec entrega o layout pronto e testado com rotas fictícias.
- Notificações (o sino aparece desabilitado) e o indicador de estado do servidor (removido).
- Troca de tema funcionando (a opção aparece desabilitada no menu do usuário) e o tema escuro.
- Layout específico para celular: por decisão do usuário, o celular usa a mesma gaveta do tablet por enquanto.
- Cargos do usuário: o campo fica preparado, mas mostra o e-mail até o módulo de cargos existir (§10.9).
- Permissões por perfil na navegação (todos os itens aparecem para todos).

---

## 3. Inventário: o que o Figma mostra

| Elemento no Figma | Região | Componente |
|-------------------|--------|------------|
| Logotipo "RistoApp" | Sidebar | `BrandLogo` `lg` (UI-01) |
| Símbolo do prato com a colher (arquivo à parte, revisão 1) | Sidebar recolhida; aba do navegador | `BrandLogo variant="mark"` (UI-01, revisão 6); favicon (§10.14) |
| Seis itens de navegação com ícone (Painel, Estoque, Movimentações, Contagem, Compras, Configurações) | Sidebar | `AppSidebarNav` |
| Item ativo em cartão branco, texto vermelho | Sidebar | `AppSidebarNav` (estado ativo) |
| Cartão do usuário: avatar com iniciais, nome, cargo | Sidebar | `AppSidebarUserCard` + `BaseAvatar` |
| "Início > Configurações" | Header | `BaseBreadcrumb` |
| Sino com ponto vermelho | Header | `BaseIconButton` (desabilitado, sem ponto; D8) |
| Círculo vermelho com ícone de usuário | Header | `BaseIconButton` + `BaseAvatar` + `AppUserMenu` (UI-02) |
| "RISTOAPP MANAGEMENT SYSTEM © 2026 — INDUSTRIAL PERFORMANCE CORE" | Footer | `AppFooter` (texto encurtado; D4) |
| "Termos", "Ajuda" | Footer | `BaseLink` `subtle` |
| "Servidor Online" com ponto verde | Footer | Removido (decisão do usuário) |
| — (não desenhado) botão de recolher / abrir menu | Header | `BaseIconButton` |
| — (não desenhado) sidebar recolhida | Desktop | `AppSidebar` `collapsed` + `BaseTooltip` |
| — (não desenhado) gaveta do tablet e celular | Abaixo de 1024 px | `BaseDrawer` |

### 3.1. Medidas extraídas do Figma (1280 × 1024)

| Medida | Figma | Implementação |
|--------|-------|---------------|
| Largura da sidebar | 256 px, borda direita `slate-200` a 80% | `w-64`, `border-r border-border/80` |
| Fundo da sidebar | `#EDF0F2` | token `sidebar` |
| Fundo da área de conteúdo | `#F8F9FA` | token `app-background` |
| Logotipo | 166 × 40 px, centralizado, topo a 76 px | `BrandLogo size="lg"`, `pt-19` |
| Símbolo dentro do logotipo (o "o" de "Risto") | 32 × 32 px, de 79 a 111 px do topo (centrado na linha de 40 px do logotipo) | Sidebar recolhida: `BrandLogo variant="mark" size="md"` na mesma linha de 40 px, centralizado na faixa de 72 px |
| Espaço entre logotipo e navegação | 58 px | `pb-14.5` |
| Margem lateral da navegação | 24 px | `px-6` |
| Item de navegação | 207 × 42 px, raio 12 px, ícone a 16 px da borda, 12 px entre ícone e texto | `h-11` (D3), `rounded-xl`, `px-4`, `gap-3` |
| Ícone da navegação | 20 px | `size-5` |
| Texto da navegação e do breadcrumb | Cerca de 15 px | token `text-nav` (D12) |
| Item ativo | Fundo branco, borda `slate-200` a 60%, sombra `0 1px 2px` a 5% | `bg-surface border-border/60 shadow-field` |
| Cartão do usuário | 223 × 73 px, raio 16 px, margem de 16 px, fundo branco a 60%, só borda superior | `mx-4 mb-4 rounded-2xl bg-surface/60 border-t border-border/80` (D6) |
| Avatar do cartão | 40 px, fundo `slate-200`, anel branco de 2 px, iniciais em 14 px | `BaseAvatar size="md" ring` |
| Altura do header | 64 px, borda inferior `slate-200` a 80% | `h-16`, `border-b border-border/80` |
| Margem lateral do header e do footer | 32 px | `px-8` no desktop |
| Avatar do header | 32 px, `#DC2626`, anel `#FEE2E2` de 2 px | `BaseAvatar size="sm" tone="brand" ring` |
| Distância entre sino e avatar | 16 px | `gap-2` entre botões de 44 px |
| Altura do footer | 48 px + borda superior `slate-200` | `min-h-12`, `border-t border-border` |
| Texto do footer | Cerca de 10 px, maiúsculas, `slate-400` | `text-2xs uppercase tracking-widest text-muted` (D4) |
| Links do footer | 13 px, `slate-500`, 20 px entre eles | `BaseLink variant="subtle" size="sm"`, `gap-5` |

As medidas de texto vêm da altura das maiúsculas no SVG (o Figma exportou o texto como desenho) e têm margem de ± 1 px.

---

## 4. Recomendações

| # | Recomendação | Motivo |
|---|--------------|--------|
| R1 | **A sidebar e o breadcrumb leem a mesma fonte: o `meta` das rotas.** Nenhum dos dois tem lista própria de itens | Foi a incoerência do mockup (breadcrumb em "Configurações", item ativo em "Painel"). Com uma fonte só, a divergência deixa de ser possível. Módulo novo = rota nova com `meta`, sem tocar no layout |
| R2 | **Primitivos em `shared/components/`, peças do layout em `shared/layout/`.** Avatar, botão de ícone, breadcrumb, dica e gaveta servem outras telas; a sidebar e o header só existem no layout | Mesma divisão da UI-01. Também mantém a regra da UI-02: só `shared/components/` importa `reka-ui` |
| R3 | **Gaveta e dica sobre a Reka UI** (`Dialog` e `Tooltip`), já instalada na UI-02 | A gaveta precisa prender o foco, travar a rolagem, fechar com `Esc` e devolver o foco; a dica precisa aparecer no foco do teclado e sumir com `Esc`. É o mesmo tipo de detalhe que levou à Reka na UI-02. O `Drawer` da Reka ainda está em alfa, então a gaveta usa o `Dialog`, que é estável |
| R4 | **Uma instância da navegação por vez.** No desktop existe só a sidebar fixa; abaixo de 1024 px existe só a gaveta (`v-if`, não `v-show`) | Duas navegações no DOM seriam lidas duas vezes pelo leitor de tela e duplicariam os ids |
| R5 | **Estado do layout num composable** (`useSidebar`), fornecido por `provide`/`inject` | O botão do header controla a sidebar, que é outro componente. Sem props atravessando o layout inteiro |
| R6 | **A preferência "recolhida" fica salva no navegador** (`localStorage`) | Quem prefere a sidebar recolhida não precisa recolher de novo a cada acesso. É uma preferência do aparelho, não da conta |
| R7 | **Foco movido para o conteúdo a cada navegação** | Numa SPA, trocar de página não move o foco. Sem isso, quem usa teclado ou leitor de tela continua "dentro" da sidebar depois de escolher um módulo |
| R8 | **Sem biblioteca nova para detectar o tamanho da tela.** `matchMedia` nativo dentro do `useSidebar` | É uma consulta só (`min-width: 64rem`); não justifica uma dependência |

---

## 5. Dependências novas

Nenhuma. A `reka-ui` entrou na UI-02, e os ícones são do `@lucide/vue` (UI-01).

| Ícone (`@lucide/vue`) | Uso |
|-----------------------|-----|
| `LayoutGrid`, `Box`, `ArrowLeftRight`, `ClipboardList`, `ShoppingCart`, `Settings` | Itens da navegação (usados pela NAV-01 no `meta` das rotas) |
| `PanelLeftClose`, `PanelLeftOpen` | Recolher e expandir a sidebar (desktop) |
| `Menu`, `X` | Abrir e fechar a gaveta |
| `ChevronRight` | Separador do breadcrumb |
| `Bell`, `User`, `LogOut`, `Sun`, `Moon`, `Monitor` | Header e menu do usuário |

---

## 6. Estrutura de arquivos

```
frontend/
├── index.html                                # ALTERAR — ícones da §10.14 (revisão 1)
└── public/
    ├── favicon.svg                           # CRIAR — entregue junto com a revisão 1
    ├── favicon.ico                           # CRIAR — entregue junto com a revisão 1
    └── apple-touch-icon.png                  # CRIAR — entregue junto com a revisão 1
```

```
frontend/src/
├── shared/
│   ├── assets/
│   │   ├── brand/logo-mark.svg               # (Spec UI-01, revisão 6)
│   │   └── style.css                         # ALTERAR — tokens da §7
│   ├── components/
│   │   ├── index.ts                          # ALTERAR — exportar os novos primitivos
│   │   ├── index.test.ts                     # ALTERAR — exceções de elemento raiz (§10.4, §10.5)
│   │   ├── BaseLink/BaseLink.vue             # ALTERAR — variante subtle (§10.6)
│   │   ├── BaseAvatar/
│   │   │   ├── BaseAvatar.vue
│   │   │   ├── initials.ts                   # getInitials(), testada à parte
│   │   │   ├── BaseAvatar.stories.ts
│   │   │   └── BaseAvatar.test.ts
│   │   ├── BaseIconButton/
│   │   ├── BaseBreadcrumb/
│   │   ├── BaseTooltip/
│   │   │   ├── BaseTooltip.vue
│   │   │   ├── BaseTooltipProvider.vue
│   │   │   ├── BaseTooltip.stories.ts
│   │   │   └── BaseTooltip.test.ts
│   │   └── BaseDrawer/
│   └── layout/
│       └── MainLayout/
│           ├── MainLayout.vue                # moldura: sidebar + header + conteúdo + footer
│           ├── AppSidebar.vue                # sidebar fixa do desktop (expandida ou recolhida)
│           ├── AppSidebarDrawer.vue          # a mesma sidebar dentro do BaseDrawer
│           ├── AppSidebarContent.vue         # logotipo + navegação + cartão (usado pelos dois acima)
│           ├── AppSidebarNav.vue
│           ├── AppSidebarUserCard.vue
│           ├── AppHeader.vue
│           ├── AppUserMenu.vue               # composição do BaseDropdownMenu (UI-02)
│           ├── AppFooter.vue
│           ├── use-sidebar.ts                # estado do layout + provide/inject
│           ├── use-navigation.ts             # itens da sidebar e breadcrumb a partir das rotas
│           ├── use-current-user.ts           # adaptador da sessão (Spec 12)
│           ├── navigation.ts                 # tipos do meta das rotas + HOME_ROUTE_NAME
│           ├── MainLayout.stories.ts
│           └── MainLayout.test.ts
```

As peças do layout ficam numa pasta só, com uma story e um arquivo de teste, pela mesma razão das peças do menu na UI-02: só existem juntas. Os testes dos composables (`use-sidebar`, `use-navigation`) ficam no mesmo `MainLayout.test.ts`, em blocos `describe` próprios.

---

## 7. Tokens de design — `shared/assets/style.css`

```css
:root {
  /* Área interna (Figma "Layout (Light)"). O --rs-background continua sendo o
     fundo das telas públicas (login, cadastro); ver D1. */
  --rs-app-background: #f8f9fa;               /* área de conteúdo */
  --rs-sidebar: #edf0f2;                      /* fundo da sidebar */
  --rs-surface-strong: #e2e8f0;               /* fundo do avatar neutro (slate-200) */
  --rs-primary-ring: #fee2e2;                 /* anel do avatar vermelho (red-100) */
  --rs-overlay: rgb(15 23 42 / 0.4);          /* fundo escurecido da gaveta */
}

@theme inline {
  --color-app-background: var(--rs-app-background);
  --color-sidebar: var(--rs-sidebar);
  --color-surface-strong: var(--rs-surface-strong);
  --color-primary-ring: var(--rs-primary-ring);
  --color-overlay: var(--rs-overlay);
}

@theme {
  /* Texto da navegação e do breadcrumb: 15 px no Figma, fora da escala padrão
     (mesmo caso do text-caption da UI-01) */
  --text-nav: 0.9375rem;
  --text-nav--line-height: 1.5rem;

  /* Gaveta */
  --animate-drawer-in: drawer-in 200ms ease-out;
  --animate-drawer-out: drawer-out 160ms ease-in;
  --animate-overlay-in: overlay-in 200ms ease-out;
  --animate-overlay-out: overlay-out 160ms ease-in;

  @keyframes drawer-in   { from { transform: translateX(-100%); } to { transform: translateX(0); } }
  @keyframes drawer-out  { from { transform: translateX(0); } to { transform: translateX(-100%); } }
  @keyframes overlay-in  { from { opacity: 0; } to { opacity: 1; } }
  @keyframes overlay-out { from { opacity: 1; } to { opacity: 0; } }
}
```

- A gaveta do lado direito (`side="right"`, §10.5) usa as mesmas animações com `translateX(100%)`, definidas como `drawer-right-in` e `drawer-right-out` no mesmo bloco.
- **Sombras e raios:** nenhum novo. O item ativo usa `shadow-field` (a sombra do Figma é a mesma) e a gaveta usa `shadow-popover` (UI-02).

### 7.1. Camadas (`z-index`)

| Camada | Valor | Elemento |
|--------|-------|----------|
| Header | `z-20` | Fixo no topo ao rolar a página |
| Sidebar fixa | `z-30` | Acima do header, para a sombra dos itens não ser cortada |
| Gaveta e fundo escurecido | `z-40` | Acima de todo o layout |
| Menu suspenso e dicas | `z-50` | Acima da gaveta (o menu do usuário pode ser aberto com a gaveta fechando) |
| Link "Pular para o conteúdo" | `z-60` | Acima de tudo quando focado |

---

## 8. Convenções

Valem as convenções da §8 da UI-01 e da UI-02. Além delas:

- **Faixas de tela**, com os pontos de corte do Tailwind:

| Faixa | Largura | Navegação | Header | Espaçamento lateral |
|-------|---------|-----------|--------|---------------------|
| Celular | abaixo de 640 px | Gaveta | Botão de menu + **título da página** | 16 px (`px-4`) |
| Tablet | 640 a 1023 px | Gaveta | Botão de menu + breadcrumb completo | 24 px (`sm:px-6`) |
| Desktop | a partir de 1024 px | Sidebar fixa, expandida (256 px) ou recolhida (72 px) | Botão de recolher + breadcrumb completo | 32 px (`lg:px-8`) |

- **Rolagem:** a página inteira rola; o header fica preso ao topo (`sticky`), e a sidebar fixa ocupa a altura da tela (`sticky top-0 h-dvh`) com rolagem própria se a navegação crescer. `h-dvh`, e não `h-screen`, para a barra de endereço do celular não esconder o fim da sidebar.
- **Movimento:** toda transição (largura da sidebar, gaveta, dicas) é desligada com `prefers-reduced-motion` (`motion-reduce:transition-none` e `motion-reduce:animate-none`).
- **Landmarks:** `<aside aria-label="Menu lateral">` com `<nav aria-label="Principal">`, `<header>`, `<main id="conteudo">` e `<footer>`. Um único `<main>` e uma única navegação principal por página (R4).

---

## 9. Divergências do Figma e decisões

| # | Divergência | Medida | Decisão adotada |
|---|-------------|--------|-----------------|
| D1 | Fundo da área interna diferente do token atual | Figma `#F8F9FA`; `--rs-background` é `slate-50` (`#F8FAFC`) | **Valor do Figma** (decisão do usuário), num token novo `app-background`. O `--rs-background` não muda, para não alterar as telas de login e cadastro já aprovadas |
| D2 | Breadcrumb e item ativo incoerentes no mockup | "Configurações" no breadcrumb, "Painel" ativo | O mockup é ilustrativo. Os dois são calculados da mesma rota (R1) |
| D3 | Altura do item de navegação | 42 px | **44 px** (`h-11`), a área de toque mínima (D1 da UI-01) |
| D4 | Texto do footer | Texto longo em 10 px, `slate-400` sobre branco: **2,56:1** | Só "RISTOAPP MANAGEMENT SYSTEM © {ano}" (decisão do usuário), em **11 px** (`text-2xs`) e **`text-muted`** (4,76:1). O ano vem da data atual, para não envelhecer |
| D5 | Estados da navegação não desenhados | Só padrão e ativo | Hover: fundo `surface` a 60% e texto `text`. Foco: o foco neutro da UI-01 (D7). O ativo continua reconhecível sem cor: fundo branco, peso semibold e `aria-current="page"` |
| D6 | Cartão do usuário com desfoque de fundo e só a borda superior | `backdrop-filter: blur(4px)`, borda só em cima | **Sem desfoque**: sobre um fundo liso ele não tem efeito e custa desempenho. A borda só em cima foi mantida, como no Figma |
| D7 | O usuário aparece duas vezes (cartão e avatar do header) | — | O **cartão é informativo** (não clicável). O **avatar do header abre o menu** do usuário. No celular e no tablet, o cartão aparece dentro da gaveta |
| D8 | Sino com ponto vermelho sem módulo de notificações | — | **Desabilitado e sem o ponto** (decisão do usuário). Continua focável, com nome "Notificações (em breve)" e dica, pelo mesmo motivo de D2 da UI-02 |
| D9 | "Servidor Online" | — | **Removido** (decisão do usuário) |
| D10 | Sidebar recolhida, gaveta e botões de controle não desenhados | Figma só no desktop expandido | Definidos nesta spec (§10.10 a §10.12). **Validar com o design** pelas stories |
| D11 | Não existia versão só-símbolo do logotipo | O `BrandLogo` tem 166 px de largura; a sidebar recolhida tem 72 px | **Resolvido na revisão 1:** o design entregou o símbolo, e a sidebar recolhida usa o `BrandLogo variant="mark"` (§10.10) |
| D12 | Tamanho do texto da navegação e do breadcrumb | Cerca de 15 px | Token `text-nav` (15 px), para bater com o Figma |
| D13 | Avatar do header com ícone, cartão com iniciais | — | Mantido como no Figma. O avatar do header é um botão; o ícone deixa claro que ele leva à conta |
| D14 | Margens diferentes na sidebar | Navegação a 24 px das bordas, cartão a 16 px | Mantidas como no Figma |
| D15 | Botão de recolher no header, antes do breadcrumb | O breadcrumb do Figma começa a 32 px da borda | O breadcrumb passa a começar depois do botão (44 px + 12 px de espaço). É a mesma posição do botão de menu no tablet, para o controle da navegação ficar sempre no mesmo lugar |

---

## 10. Especificação

Ordem sugerida de implementação: tokens (§7) → `BaseAvatar` → `BaseIconButton` → `BaseTooltip` → `BaseBreadcrumb` → `BaseDrawer` → variante `subtle` do `BaseLink` → `navigation.ts` e `use-navigation.ts` → `use-sidebar.ts` → `use-current-user.ts` → `AppSidebarNav` → `AppSidebarUserCard` → `AppSidebarContent` → `AppSidebar` e `AppSidebarDrawer` → `AppUserMenu` → `AppHeader` → `AppFooter` → `MainLayout` → stories → testes.

### 10.1. `BaseAvatar`

| Prop | Tipo | Padrão | Descrição |
|------|------|--------|-----------|
| `name` | `string` | — | Nome da pessoa; gera as iniciais |
| `icon` | `Component` | `User` | Ícone mostrado quando não há `name`, ou sempre que for passado |
| `size` | `'sm' \| 'md'` | `'md'` | 32 e 40 px |
| `tone` | `'neutral' \| 'brand'` | `'neutral'` | `neutral`: fundo `surface-strong`, conteúdo `text-body`. `brand`: fundo `primary`, conteúdo branco |
| `ring` | `boolean` | `false` | Anel de 2 px: branco no `neutral`, `primary-ring` no `brand` |

- Círculo (`rounded-full`), conteúdo centralizado. Iniciais em `font-semibold`: 14 px no `md`, 12 px no `sm`. Ícone de 16 px.
- **Iniciais (`initials.ts`):** primeira letra da primeira palavra e da última palavra, em maiúsculas. "Carlos André" → "CA"; "Maria da Silva" → "MS"; "Carlos" → "C"; nome vazio ou só espaços → ícone. Acentos preservados ("Ágata Luz" → "ÁL").
- **Decorativo** (`aria-hidden="true"`): o avatar sempre aparece ao lado do nome escrito ou dentro de um botão com nome acessível.
- Foto do usuário fica fora do escopo; quando existir, entra como prop `src` numa revisão.

### 10.2. `BaseIconButton`

Botão só com ícone. Usado no header (menu, recolher, sino, avatar) e dentro da gaveta (fechar).

| Prop | Tipo | Padrão | Descrição |
|------|------|--------|-----------|
| `label` | `string` | — | Nome acessível (**obrigatório**) e texto da dica |
| `icon` | `Component` | — | Ícone de 20 px. Opcional se o slot `default` for usado |
| `shape` | `'rounded' \| 'circle'` | `'rounded'` | `rounded-xl` ou `rounded-full` |
| `disabled` | `boolean` | `false` | Ver abaixo |
| `tooltip` | `boolean` | `true` | Mostra o `label` numa `BaseTooltip` ao passar o mouse ou focar |

| Slot | Uso |
|------|-----|
| `default` | Substitui o ícone (ex.: o `BaseAvatar` do header) |

- Área de 44 × 44 px (`size-11`), `type="button"`, ícone `text-muted`; hover `bg-surface-subtle` e ícone `text-text`; foco neutro da UI-01.
- **Desabilitado com `aria-disabled`, e não com `disabled` nativo.** Um botão só de ícone não tem texto visível que explique por que não funciona. Focável, ele ainda mostra a dica ("Notificações (em breve)") e o leitor de tela anuncia o nome e o estado. O clique é ignorado, o cursor fica `not-allowed` e a opacidade cai para 60%. É a mesma lógica do D2 da UI-02 e é diferente do `BaseButton`, que tem texto visível.
- **Uso como gatilho do menu (UI-02):** o `BaseIconButton` tem um único elemento raiz (`<button>`) e repassa atributos e `ref`, como o `as-child` da Reka exige. Quando envolvido pela `BaseTooltip` (`tooltip` ativo), a raiz continua sendo o `<button>`: a dica é teleportada.
- **Nome e dica iguais:** a Reka liga a dica ao botão por `aria-describedby`, o que faria o leitor de tela ler o nome duas vezes. Com `tooltip` ativo, o botão passa à `BaseTooltip` a opção `decorative` (§10.4), que remove essa ligação. **Conferir na implementação**; se a Reka não permitir, a leitura dupla é aceita, porque é menos grave que um botão sem dica.

### 10.3. `BaseBreadcrumb`

| Prop | Tipo | Padrão | Descrição |
|------|------|--------|-----------|
| `items` | `BreadcrumbItem[]` | — | Do mais geral ao atual. O último é a página atual |
| `compact` | `boolean` | `false` | Abaixo de 640 px, mostra só o item atual |

```ts
export interface BreadcrumbItem {
  label: string
  to?: RouteLocationRaw   // ausente no item atual
}
```

- `<nav aria-label="Caminho de navegação">` com `<ol>`. Cada item é um `<li>`.
- Itens anteriores: `RouterLink` em `text-nav text-muted`, sem sublinhado; hover `text-text` e sublinhado. Não usa o `BaseLink` porque nenhuma variante dele tem esse visual (o `muted` é sempre sublinhado), e o breadcrumb é um padrão próprio.
- Item atual: `<span aria-current="page">` em `text-nav font-semibold text-text`, sem link. Nomes longos são cortados com reticências (`truncate`), com o nome completo no `title`.
- Separador: `ChevronRight` de 16 px em `text-placeholder`, `aria-hidden`, com 8 px de cada lado (`gap-2`).
- Com `compact`: abaixo de 640 px, os itens anteriores e os separadores ficam ocultos (`max-sm:hidden`) e o atual aparece como título da página.

### 10.4. `BaseTooltip` e `BaseTooltipProvider`

Dica curta sobre um elemento. Envolve `TooltipRoot`, `TooltipTrigger` (`as-child`), `TooltipPortal` e `TooltipContent` da Reka.

| Prop | Tipo | Padrão | Descrição |
|------|------|--------|-----------|
| `text` | `string` | — | Texto da dica (obrigatório) |
| `side` | `'top' \| 'right' \| 'bottom' \| 'left'` | `'bottom'` | Lado preferido; a Reka inverte se colidir com a borda |
| `disabled` | `boolean` | `false` | Não mostra a dica (usado na sidebar expandida, onde o texto já aparece) |
| `decorative` | `boolean` | `false` | A dica repete o nome do elemento; não liga por `aria-describedby` (§10.2) |

| Slot | Uso |
|------|-----|
| `default` | O elemento que recebe a dica (um único elemento focável) |

- Visual: fundo `text` (slate-900), texto `surface`, `text-xs font-medium`, `px-2 py-1`, `rounded-md`, `shadow-popover`, 8 px de distância, `z-50`.
- Aparece com hover (atraso de 300 ms) e com foco do teclado (imediato); some com `Esc`, ao tirar o mouse ou o foco. Em telas de toque, não aparece: nada no layout depende da dica para funcionar.
- **`BaseTooltipProvider`:** a Reka exige um provedor acima das dicas. O `MainLayout` usa um só, com `delay-duration="300"` e `skip-delay-duration="300"`: depois da primeira dica, as dicas vizinhas (itens da sidebar recolhida) aparecem sem espera.
- **Elemento raiz:** nenhum dos dois tem elemento próprio (a dica é teleportada). O `index.test.ts` registra as exceções, como o `BaseDropdownMenu` da UI-02.

### 10.5. `BaseDrawer`

Painel lateral modal. Envolve `DialogRoot`, `DialogPortal`, `DialogOverlay`, `DialogContent`, `DialogTitle` e `DialogClose` da Reka.

| Prop / model | Tipo | Padrão | Descrição |
|--------------|------|--------|-----------|
| `v-model:open` | `boolean` | `false` | Aberto ou fechado |
| `title` | `string` | — | Nome acessível do painel (obrigatório) |
| `hideTitle` | `boolean` | `false` | Título só para leitores de tela (`sr-only`) |
| `side` | `'left' \| 'right'` | `'left'` | Lado de onde o painel entra |
| `width` | `'sm' \| 'md'` | `'sm'` | 256 px ou 320 px, nunca mais que 85% da tela (`max-w-[85vw]`) |
| `closeLabel` | `string` | `'Fechar'` | Nome do botão de fechar |

| Slot | Uso |
|------|-----|
| `default` | Conteúdo do painel |

| Evento | Quando |
|--------|--------|
| `close-auto-focus` | Repassado da Reka, antes de devolver o foco. Com `preventDefault()`, quem usa decide para onde vai o foco (§10.13) |

- Fundo escurecido `bg-overlay` em tela cheia; painel de altura total (`h-dvh`) com fundo `surface`, `shadow-popover` e `z-40`. Animações `drawer-in`/`drawer-out` e `overlay-in`/`overlay-out` (§7).
- Botão de fechar: `BaseIconButton` com `X`, no canto superior do painel, do lado oposto à borda da tela.
- **Comportamento (Reka):** foco preso dentro do painel, rolagem da página travada, fecha com `Esc`, com clique no fundo escurecido e com o botão de fechar, e devolve o foco a quem abriu. O foco inicial vai para o primeiro elemento focável.

### 10.6. `BaseLink` — variante `subtle` (ALTERAR)

| Variante | Visual | Uso |
|----------|--------|-----|
| `subtle` | Texto `text-muted`, sem sublinhado; hover `text-text` e sublinhado | Links fora de texto corrido, em áreas secundárias (footer) |

Não fere a regra da UI-01 sobre links só pela cor: essa regra vale para links **dentro de uma frase**, que continuam usando `inline`. No footer, os links ficam isolados e em posição de links.

### 10.7. Contrato de navegação — `navigation.ts`

A sidebar e o breadcrumb não têm lista própria: leem o `meta` das rotas (R1). Esta spec define os campos; a NAV-01 cria as rotas com eles.

```ts
import type { Component } from 'vue'

declare module 'vue-router' {
  interface RouteMeta {
    /** Nome da página: breadcrumb, título no celular e texto do item na sidebar. */
    title?: string
    /** Presente = a rota aparece na sidebar. */
    nav?: {
      icon: Component
      order: number          // posição na sidebar, crescente
    }
  }
}

/** Rota do Painel. "Início" no breadcrumb leva a ela. Nome confirmado pela NAV-01. */
export const HOME_ROUTE_NAME = 'painel'
```

### 10.8. `use-navigation.ts`

| Retorno | Tipo | Regra |
|---------|------|-------|
| `items` | `ComputedRef<NavItem[]>` | Rotas com `meta.nav` e `name`, em ordem de `meta.nav.order`. Cada item: `{ name, label: meta.title, icon, to: { name } }` |
| `activeName` | `ComputedRef<string \| undefined>` | Do registro mais específico para o mais geral em `route.matched`, o primeiro com `meta.nav`. Assim `/estoque/itens/42` mantém "Estoque" ativo |
| `breadcrumb` | `ComputedRef<BreadcrumbItem[]>` | Ver abaixo |
| `pageTitle` | `ComputedRef<string>` | O `label` do último item do breadcrumb |

**Regras do breadcrumb:**
- Na rota `HOME_ROUTE_NAME`: só `[{ label: 'Início' }]` (decisão do usuário).
- Em outras rotas: `Início` (com `to` para `HOME_ROUTE_NAME`) seguido de cada registro de `route.matched` que tenha `meta.title`, do mais geral ao mais específico. O último fica sem `to`.
- Exemplo: em `/estoque` → "Início › Estoque". Numa futura `/estoque/itens/42` com títulos nos dois níveis → "Início › Estoque › Item".
- Uma rota sem `meta.title` não aparece no breadcrumb. Se nenhuma tiver, o breadcrumb fica só com "Início" (sem link), e um aviso aparece no console em desenvolvimento.

### 10.9. `use-current-user.ts`

Adaptador entre a sessão (Spec 12) e o layout. Nenhuma peça do layout lê a sessão diretamente.

```ts
export interface CurrentUser {
  name: string
  email: string
  /** Cargo exibido ("Chef Executivo"). null enquanto o módulo de cargos não existe. */
  role: string | null
}
```

- `role` sai **sempre `null`** por enquanto, com o comentário `// TODO(cargos): mapear o cargo quando o módulo for concluído`. O ponto de mudança é só este arquivo.
- **Texto secundário do usuário** (cartão e menu): `role ?? email` (decisão do usuário). E-mails longos são cortados com reticências, com o texto completo no `title`.
- Sem nome na sessão, o nome exibido é o e-mail, e o avatar mostra o ícone.

### 10.10. Sidebar — `AppSidebarContent`, `AppSidebarNav`, `AppSidebarUserCard`

`AppSidebarContent` recebe `collapsed: boolean` e monta, de cima para baixo, o logotipo, a navegação e o cartão do usuário (este preso ao fim, `mt-auto`).

**Logotipo:** `BrandLogo size="lg"`, centralizado, `pt-19 pb-14.5` (§3.1). Não é link: o Painel já é o primeiro item da navegação.

**Recolhida (revisão 1):** `BrandLogo variant="mark" size="md"` (32 px), centralizado na faixa de 72 px, dentro de uma linha de 40 px de altura com o mesmo `pt-19 pb-14.5`. Assim o símbolo fica exatamente na altura em que estava o "o" do logotipo, e os itens da navegação não mudam de posição vertical. Ao recolher ou expandir, a troca entre logotipo e símbolo é imediata (sem animação própria), acompanhando a transição de largura da sidebar.

**Navegação (`AppSidebarNav`):** `<nav aria-label="Principal">` com `<ul>`, `px-6`, `gap-1`, um `RouterLink` por item de `useNavigation().items`.

| Estado | Visual |
|--------|--------|
| Padrão | `h-11 px-4 gap-3 rounded-xl border border-transparent`, texto `text-nav font-medium text-body`, ícone de 20 px em `text-muted` |
| Hover | Fundo `surface` a 60%, texto `text` |
| Ativo | Fundo `surface`, `border-border/60`, `shadow-field`, texto e ícone `primary`, `font-semibold`, `aria-current="page"` |
| Foco (teclado) | Foco neutro da UI-01 (D7) |

A borda transparente no estado padrão evita que o item "pule" 1 px ao ficar ativo.

**Recolhida (72 px):** `px-3`; itens de 48 × 44 px com o ícone centralizado; o texto continua no DOM como `sr-only` (é o nome acessível do link), e cada item ganha uma `BaseTooltip side="right"` com o texto. Expandida, a dica fica desligada (`disabled`).

**Cartão do usuário (`AppSidebarUserCard`):** `mx-4 mb-4 p-4`, `rounded-2xl`, `bg-surface/60`, `border-t border-border/80`, `flex items-center gap-3`.
- `BaseAvatar size="md" ring :name="user.name"`.
- Nome: `text-sm font-semibold text-text truncate`. Linha secundária: `text-xs text-muted truncate` (§10.9).
- Não é interativo (D7).
- Recolhida: só o avatar, centralizado, sem o fundo e a borda do cartão, dentro de uma `BaseTooltip side="right"` com o nome. Como o avatar é decorativo e a dica precisa de um elemento focável, o avatar fica num `<span tabindex="0">` com `aria-label` igual ao nome.

### 10.11. `AppSidebar` (desktop) e `AppSidebarDrawer` (tablet e celular)

**`AppSidebar`** (só a partir de 1024 px):
- `<aside aria-label="Menu lateral" id="menu-lateral">`, `sticky top-0 h-dvh overflow-y-auto`, `bg-sidebar border-r border-border/80`, `z-30`.
- Largura `w-64` ou, recolhida, `w-18` (72 px), com `transition-[width] duration-200`. O texto dos itens some junto (`opacity`), sem quebrar linha durante a animação (`whitespace-nowrap overflow-hidden`).

**`AppSidebarDrawer`** (abaixo de 1024 px):
- `BaseDrawer` com `title="Menu"` e `hideTitle`, `side="left"`, `width="sm"`, fundo do painel `bg-sidebar`.
- Conteúdo: `AppSidebarContent` **sempre expandido** (a gaveta nunca fica recolhida).
- Fecha com os comportamentos do `BaseDrawer` e também quando: a rota muda (item escolhido), ou a tela passa a ter 1024 px ou mais.

### 10.12. `AppHeader`, `AppUserMenu` e `AppFooter`

**`AppHeader`:** `<header>`, `sticky top-0 z-20 h-16`, `bg-surface border-b border-border/80`, `px-4 sm:px-6 lg:px-8`, `flex items-center gap-3`.

| Posição | Elemento | Detalhe |
|---------|----------|---------|
| Esquerda | Botão da navegação | Desktop: `PanelLeftClose` / `PanelLeftOpen`, nome "Recolher menu" / "Expandir menu", `aria-expanded` (expandida = `true`) e `aria-controls="menu-lateral"`. Abaixo de 1024 px: `Menu`, nome "Abrir menu", `aria-expanded` com o estado da gaveta |
| Esquerda | `BaseBreadcrumb` | `compact`, com `useNavigation().breadcrumb`. `min-w-0 flex-1` para cortar com reticências em vez de empurrar os botões |
| Direita | Sino | `BaseIconButton` com `Bell`, `label="Notificações (em breve)"`, `disabled` (D8) |
| Direita | Menu do usuário | `AppUserMenu` |

**`AppUserMenu`** (composição da UI-02):

```vue
<BaseDropdownMenu align="end" width="md">
  <template #trigger>
    <BaseIconButton shape="circle" :label="`Menu do usuário: ${user.name}`" :tooltip="false">
      <BaseAvatar size="sm" tone="brand" ring />
    </BaseIconButton>
  </template>

  <!-- Cabeçalho informativo, não focável -->
  <div class="flex items-center gap-3 px-3 py-2.5">
    <BaseAvatar size="md" :name="user.name" />
    <div class="min-w-0">
      <p class="truncate text-sm font-semibold text-text">{{ user.name }}</p>
      <p class="truncate text-xs text-muted" :title="secondary">{{ secondary }}</p>
    </div>
  </div>
  <BaseDropdownMenuSeparator />

  <BaseDropdownMenuRadioGroup :model-value="'light'" label="Tema" disabled>
    <template #aside><BaseBadge>Em breve</BaseBadge></template>
    <BaseDropdownMenuRadioItem value="light" :icon="Sun">Claro</BaseDropdownMenuRadioItem>
    <BaseDropdownMenuRadioItem value="dark" :icon="Moon">Escuro</BaseDropdownMenuRadioItem>
    <BaseDropdownMenuRadioItem value="system" :icon="Monitor">Sistema</BaseDropdownMenuRadioItem>
  </BaseDropdownMenuRadioGroup>
  <BaseDropdownMenuSeparator />

  <BaseDropdownMenuItem :to="{ name: LOGOUT_ROUTE_NAME }" :icon="LogOut">Sair</BaseDropdownMenuItem>
</BaseDropdownMenu>
```

- `secondary` é `role ?? email` (§10.9). O tema fica fixo em "Claro", sem estado.
- `LOGOUT_ROUTE_NAME` é o nome da **rota de logout que já existe**, importado de onde ela é definida (confirmar o nome e o arquivo na implementação). O menu não chama a API de logout: quem faz isso é a rota.
- Sem dica no avatar (`tooltip: false`): o menu que abre já mostra o nome.

**`AppFooter`:** `<footer>`, `min-h-12`, `bg-surface border-t border-border`, mesmo `px` do header, `flex flex-wrap items-center justify-between gap-x-5 gap-y-2 py-3`.
- Esquerda: `<p>` com "RistoApp Management System © {ano}", escrito normalmente e transformado em maiúsculas por CSS (`uppercase`), pela mesma razão dos rótulos da UI-01: o leitor de tela lê as palavras, e não letra por letra. Visual de D4.
- Direita: "Termos" e "Ajuda", `BaseLink variant="subtle" size="sm"`, com os **mesmos destinos** de "Termos de uso" (Spec 11) e "Fale com o suporte" (Spec 10).
- Abaixo de 640 px: os dois blocos empilhados e centralizados.

### 10.13. `MainLayout` e `use-sidebar.ts`

**Estrutura:**

```
<BaseTooltipProvider>
  <a href="#conteudo">Pular para o conteúdo</a>          ← sr-only até receber foco
  <div class="min-h-dvh bg-app-background lg:flex">
    <AppSidebar v-if="isDesktop" />
    <AppSidebarDrawer v-else v-model:open="drawerOpen" />
    <div class="flex min-h-dvh min-w-0 flex-1 flex-col">
      <AppHeader />
      <main id="conteudo" tabindex="-1" class="flex-1 p-4 sm:p-6 lg:p-8 focus:outline-none">
        <RouterView />
      </main>
      <AppFooter />
    </div>
  </div>
</BaseTooltipProvider>
```

- O footer fica no fim do fluxo: preso ao pé da tela quando o conteúdo é curto (como no Figma) e empurrado para baixo quando o conteúdo é longo.
- **Link "Pular para o conteúdo":** primeiro elemento focável da página; quando focado, aparece no canto superior esquerdo (`z-60`, fundo `surface`, borda, foco neutro).

**`use-sidebar.ts`:**

| Estado | Tipo | Regra |
|--------|------|-------|
| `isDesktop` | `Ref<boolean>` | `matchMedia('(min-width: 64rem)')`, atualizado pelo evento `change`; o ouvinte é removido ao desmontar |
| `collapsed` | `Ref<boolean>` | Lido de `localStorage['ristoapp:sidebar-collapsed']` ao iniciar; gravado a cada mudança. Leitura e gravação em `try/catch`: sem armazenamento (navegação privada restrita), vale `false` |
| `drawerOpen` | `Ref<boolean>` | Volta a `false` quando a rota muda e quando `isDesktop` passa a `true` |
| `toggle()` | `() => void` | Desktop: inverte `collapsed`. Abaixo de 1024 px: abre a gaveta |

Criado uma vez no `MainLayout` e fornecido por `provide`/`inject` (chave `SIDEBAR_CONTEXT`), como o `field-context.ts` da UI-01.

**Foco a cada navegação (R7):** num `router.afterEach` registrado pelo `MainLayout` (e removido ao desmontar), quando o caminho muda, e não na primeira carga, o foco vai para o `<main>` (`focus({ preventScroll: true })`) no próximo `tick`. Se a navegação veio da gaveta, o `MainLayout` cancela a devolução de foco da gaveta (`close-auto-focus` com `preventDefault()`), para o foco não voltar ao botão de menu.

### 10.14. Favicon e ícones do navegador (revisão 1)

Os três arquivos são entregues junto com esta revisão, gerados a partir do símbolo original do design (`RistoAppIcon.svg`), e ficam em `frontend/public/`. Ficam em `public/`, e não em `src/assets/`, porque são referenciados por endereço fixo no `index.html` e não passam pelo empacotador.

| Arquivo | Conteúdo | Para quê |
|---------|----------|----------|
| `favicon.svg` | O símbolo, com um disco branco (`r = 10,9`) e um retângulo branco no cabo da colher atrás do desenho | Navegadores atuais. Nítido em qualquer tamanho e densidade de tela |
| `favicon.ico` | 16, 32 e 48 px, gerados a partir do `favicon.svg` | Navegadores e ferramentas que não leem favicon em SVG (leitores de RSS, favoritos exportados, alguns agregadores) |
| `apple-touch-icon.png` | 180 × 180 px, fundo branco, símbolo com 140 px centralizado | Atalho na tela inicial do iPhone e do iPad (tablet da cozinha). O iOS não aceita transparência e pintaria o fundo de preto |

**Por que o disco branco no favicon:** no símbolo original, a colher e os arcos são vazados e mostram a cor de fundo. Numa aba escura, a colher ficaria escura e se misturaria ao vermelho (contraste do vermelho sobre a aba escura do Chrome: 2,2:1). Com o interior branco, o desenho fica igual em abas claras e escuras, sem precisar de uma variante por tema (`prefers-color-scheme`). O `logo-mark.svg` usado dentro da aplicação continua **sem** o disco, fiel ao original, porque fica sempre sobre fundo claro.

**`index.html`** (ALTERAR, dentro do `<head>`):

```html
<link rel="icon" href="/favicon.ico" sizes="32x32" />
<link rel="icon" href="/favicon.svg" type="image/svg+xml" />
<link rel="apple-touch-icon" href="/apple-touch-icon.png" />
```

- O `sizes="32x32"` no `.ico` faz o Chrome preferir o SVG quando consegue lê-lo.
- Qualquer ícone anterior (o `vite.svg` do modelo inicial do Vite, por exemplo) é removido do `index.html` e da pasta `public/`.
- **Para gerar de novo** (se o símbolo mudar): renderizar o `favicon.svg` em 512 px com fundo transparente e reduzir para 16, 32 e 48 px num único `.ico`; para o `apple-touch-icon.png`, renderizar o símbolo em 140 px centralizado num quadro branco de 180 px.

---

## 11. Storybook

- **Primitivos:** uma story por componente e estado, como na UI-01: `BaseAvatar` (iniciais, ícone, tamanhos, tons, anel), `BaseIconButton` (padrão, desabilitado, circular, com avatar), `BaseBreadcrumb` (um nível, dois, três, nome longo, `compact`), `BaseTooltip` (quatro lados), `BaseDrawer` (esquerda, direita, larguras).
- **Layout (`MainLayout.stories.ts`)**, com um router em memória, as seis rotas fictícias da NAV-01 e um usuário fictício:
  - "Desktop" (1280 × 1024), para comparar com o Figma lado a lado.
  - "Desktop — recolhida" (com o símbolo no lugar do logotipo).
  - "Tablet" (768 × 1024), com a gaveta aberta e fechada.
  - "Celular" (375 × 812), com a gaveta aberta e fechada.
  - "Usuário sem cargo" (mostra o e-mail) e "Nome longo" (reticências).
  - "Menu do usuário aberto".
- **Acessibilidade:** as stories com gaveta, menu ou dica aberta configuram o `@storybook/addon-a11y` para analisar o documento inteiro (conteúdo teleportado; ver UI-02, §12).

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
