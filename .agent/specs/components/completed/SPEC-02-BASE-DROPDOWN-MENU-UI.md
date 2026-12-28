# Spec UI-02 — Menu suspenso (`BaseDropdownMenu`)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-09-29) — revisão 5 |
| Camada       | Frontend (Vue 3 + TypeScript + Tailwind 4) |
| Dependências | Spec UI-01 (componentes primitivos e tokens), Spec 09 (ferramentas de teste) |
| Bloqueia     | Spec UI-03 (menu do usuário no header) e os menus de ação das tabelas do `inventory` |
| Referência   | `.agent/docs/components/figma/` (links com `node-id` em `LINKS.md`) — "Layout (Light)" e "Header - TopBar (Light)". O Figma mostra só o **gatilho** (avatar vermelho do header); o menu aberto não foi desenhado (D1) |

**Revisões** (a UI-02 ocupa o número que a UI-01 reservava ao Select, que passa a UI-04; a UI-03 é o layout principal):

- **Rev. 1:** os frames do Figma ficam em `.agent/docs/components/figma/` (não em `docs/layout/figma/`).
- **Rev. 2 (Etapa 0):**
  - O projeto não tinha ESLint nem script `lint`: entram um `frontend/eslint.config.js` **mínimo** (parser de Vue e TypeScript e só a `no-restricted-imports` da §6) e `"lint": "eslint ."`. Regras gerais de estilo ficam fora do escopo.
  - Entram `frontend/src/test-setup.ts` e `setupFiles` no `vite.config.ts` (o item 2 ficou sem efeito, ver Rev. 3).
  - A `reka-ui@2.10.5` já estava instalada.
- **Rev. 3 (implementação):**
  - **Item desabilitado (D2):** o item usa `as-child` da Reka sobre o próprio elemento (`div`, `RouterLink` ou `a`), que recebe `aria-disabled="true"`; os atributos do elemento vencem os da Reka. O item **não** recebe `data-disabled` (a Reka o usa para pular itens nas setas); o estilo usa `aria-disabled:` do Tailwind. O `select` é cancelado com `preventDefault()` e o menu continua aberto. Item desabilitado com `to`/`href` vira `div`, para nunca navegar.
  - **Grupo de opções:** o `DropdownMenuRadioItem` da Reka troca o valor mesmo com o `select` cancelado; por isso cada opção desabilitada se registra no grupo (`menu-context.ts`), que ignora a mudança para ela e tudo quando está `disabled`. Caso de teste a mais: opção desabilitada num grupo habilitado.
  - **`index.test.ts`:** além do `BaseDropdownMenu` (sem raiz própria), as cinco peças internas saem do teste genérico (só renderizam dentro de um menu aberto); o `BaseDropdownMenu.test.ts` confere que repassam classes à raiz. Exportações: de 13 para 19.
  - **Complementos do jsdom (§11):** nenhum se mostrou necessário (testes abrem o menu pelo teclado); foram removidos, com o arquivo de setup. A Reka devolve o foco ao gatilho num `setTimeout`: o caso 04 espera com `vi.waitFor`.
  - **Lint:** mensagem da regra em inglês.
  - **Stories:** o addon a11y analisa o `body` sem as regras de página (`region`, `landmark-one-main`, `page-has-heading-one`); na "Lista longa", `scrollable-region-focusable` é desligada (falso positivo: as setas movem o foco e a Reka rola o item). Axe sem violações nas nove stories.
  - **Testes a mais:** abertura com `Espaço` e `↓`. Conferido no navegador: altura 44 px, largura 256 px, sem trava de rolagem, abertura por clique, fechamento por clique fora, `Tab` e clique no item. Movimento reduzido conferido pela classe `motion-reduce:animate-none`; o teste com a preferência ativada no sistema fica no roteiro manual da Etapa 5.
- **Rev. 4 (destaque e cursor, validação V1):**
  - O destaque do item (`data-highlighted`, mouse e teclado) passa de `surface-subtle` para o vermelho da marca: fundo `highlight` (`primary` a 8%) e borda `highlight-border` (`primary` a 20%), tokens novos em `style.css`; texto e ícone em `brand` (`#D40505`), com transição de cor (desligada com movimento reduzido). Borda transparente fora do destaque (o item segue com 44 px).
  - **Exceção à D10 da UI-01** (`brand` só no logotipo): `brand` sobre o fundo a 8% dá 4,86:1; `primary` daria 4,27:1, abaixo de 4,5:1 em 14 px.
  - Cursor: itens com `cursor-pointer` (`not-allowed` se desabilitados). Regra de base no `style.css` devolve o `pointer` a todo `button` habilitado (`BaseButton`, `BaseIconButton`, olho do `BasePasswordInput`, gatilhos de menu); `cursor-not-allowed` e `cursor-wait` continuam vencendo.
  - Os mesmos tokens valem para os itens de navegação da UI-03 (Rev. 4).
- **Rev. 5 (um só destaque para teclado e mouse):** o contorno interno de foco por teclado (D4, `focus-border`) sai; o item destacado tem o mesmo visual com teclado e mouse (fundo `highlight`, borda `highlight-border`, texto e ícone em `brand`). Não há `:focus-visible` próprio (a Reka foca o item também no hover, e o Chrome mantém o `:focus-visible` após o teclado, o que apareceria de forma imprevisível para o mouse). O foco segue visível pela cor, fundo e borda. Axe sem violações.

---

## 1. Objetivo

Criar o menu suspenso em `shared/components/BaseDropdownMenu/`: um botão que abre uma lista de ações ou opções, com navegação completa por teclado, foco gerenciado e o visual dos tokens da UI-01. Primeiro uso: menu do usuário no header (UI-03), com nome e cargo, tema (desabilitado, "Em breve") e "Sair". O mesmo componente atende os menus de ação ("Editar", "Duplicar", "Excluir") das tabelas do `inventory`.

## 2. Escopo

**Dentro:** dependência `reka-ui` (base headless); seis componentes (`BaseDropdownMenu`, `…Item`, `…Label`, `…Separator`, `…RadioGroup`, `…RadioItem`); itens de ação, de navegação (rota interna ou endereço externo), grupos de opção única e itens desabilitados; tokens novos (sombra flutuante e animação de abertura); regra de lint que impede importar `reka-ui` fora de `shared/components/`; stories, testes e ajustes do jsdom.

**Fora:** submenus, itens de checkbox, busca no menu e atalhos exibidos (entram quando uma tela precisar); menu de contexto; a composição do menu do usuário e o gatilho com avatar (UI-03); a troca de tema funcionando (a opção só aparece, desabilitada); tema escuro.

## 3. Inventário: o que o menu precisa atender

- Cabeçalho com nome e cargo (UI-03): conteúdo livre no slot do menu, não focável.
- Grupo "Tema" (Claro/Escuro/Sistema, selo "Em breve"): `BaseDropdownMenuRadioGroup` (`disabled`) + `RadioItem` + `BaseBadge`.
- "Sair" para a rota de logout: `Item` com `to`. Linha entre grupos: `Separator`.
- "Editar", "Duplicar", "Excluir" numa linha de tabela (`inventory`): `Item` com `@select`. Título de seção: `Label`.

## 4. Recomendações

- **R1** Comportamento da Reka UI (headless: foco móvel, setas, Home/End, busca por letra, Esc, clique fora, colisão), visual nosso, 100% nos tokens da UI-01.
- **R2** A Reka fica escondida atrás dos `Base*`: só arquivos de `shared/components/` importam `reka-ui`, garantido por lint.
- **R3** API por composição (componentes aninhados no slot), não por prop `items`.
- **R4** Menu não modal por padrão (`modal: false`): o modal trava a rolagem e faz o layout "pular". A prop `modal` continua disponível.
- **R5** Itens desabilitados continuam focáveis (WAI-ARIA; D2).
- **R6** Área de toque de 44 px nos itens (tablet da cozinha).
- **R7** Gatilho recebido pelo slot `trigger` (`as-child`): qualquer botão com um único elemento raiz (o `index.test.ts` da UI-01 já garante).

## 5. Dependências novas

`npm install reka-ui@^2.10.5` (sucessora da Radix Vue; versão conferida em 2026-09-29; a 2.10.1 corrigiu a saída do foco com Tab em menu não modal; *tree-shaking*). **Sem `ConfigProvider`** (serve a SSR e direção de leitura; o RistoApp é SPA em português).

## 6. Estrutura de arquivos

As seis peças ficam numa pasta só (exceção à "uma pasta por componente", como o `field-context.ts` do `BaseField`).

```
frontend/
├── eslint.config.*                       # ALTERAR — restringir o import de reka-ui (R2)
└── src/
    ├── <setup do Vitest da Spec 09>      # ALTERAR — complementos do jsdom (§11; removidos na Rev. 3)
    └── shared/
        ├── assets/style.css              # ALTERAR — tokens da §7
        └── components/
            ├── index.ts                  # ALTERAR — exportar as seis peças
            ├── index.test.ts             # ALTERAR — exceção do elemento raiz (§10.1)
            └── BaseDropdownMenu/
                ├── BaseDropdownMenu.vue, BaseDropdownMenuItem.vue, BaseDropdownMenuLabel.vue,
                │   BaseDropdownMenuSeparator.vue, BaseDropdownMenuRadioGroup.vue, BaseDropdownMenuRadioItem.vue
                ├── menu-context.ts       # provide/inject: estado "desabilitado" do grupo radio
                ├── menu-styles.ts        # classes compartilhadas pelos itens
                └── BaseDropdownMenu.stories.ts, BaseDropdownMenu.test.ts
```

Importação por `@/shared/components`. **Regra de lint** (`no-restricted-imports`): para `src/**/*.{ts,vue}`, exceto `src/shared/components/**`, erro em `reka-ui` com a mensagem "Use os componentes Base* de @/shared/components (Spec UI-02, R2)." (em inglês na implementação, Rev. 3).

## 7. Tokens de design — `shared/assets/style.css`

No `@theme`: `--shadow-popover: 0 12px 32px -8px rgb(15 23 42 / 0.16), 0 2px 6px rgb(15 23 42 / 0.06)` (elementos flutuantes); `--animate-popover-in: popover-in 120ms ease-out` e `--animate-popover-out: popover-out 90ms ease-in`, com `@keyframes` de `opacity 0 → 1` e `scale(0.96) → 1` (e o inverso na saída).

- Nenhuma cor nova nesta spec (usa `surface`, `border`, `divider`, `surface-subtle`, `text`, `text-body`, `text-muted`, `focus-border`, `primary`; a Rev. 4 acrescentou `highlight`/`highlight-border`).
- Raios: menu `rounded-xl` (12 px); itens `rounded-md` (6 px), 6 px para dentro (`p-1.5`), curvas concêntricas.
- `z-index`: `z-50` do Tailwind; a tabela de camadas é da UI-03.

## 8. Convenções

Valem as da §8 da UI-01. Além delas:

- Tipos exportados: `DropdownMenuAlign`, `DropdownMenuWidth` e `DropdownMenuItemTo` (união discriminada `to`/`href`, props desestruturadas em vez de `withDefaults`; UI-01 Rev. 4 item 4).
- Ícones dos itens decorativos (`aria-hidden="true"`).
- Gatilho só de ícone recebe `aria-label` de quem usa (UI-03); a Reka acrescenta `aria-haspopup="menu"`, `aria-expanded` e `aria-controls`.
- O menu é teleportado para o `<body>` (`DropdownMenuPortal`): não é cortado por `overflow: hidden` e o `z-index` não depende do gatilho.

## 9. Divergências e decisões a validar com o design

| # | Divergência | Decisão adotada |
|---|-------------|-----------------|
| D1 | Menu aberto não desenhado | Visual derivado dos tokens da UI-01 (§10.2). **Decisão do design:** validar pela story "Menu do usuário" antes da UI-03 |
| D2 | Item desabilitado: focável ou não (a Reka pula `disabled` nas setas) | **Focável e não acionável** (`aria-disabled="true"`), como o WAI-ARIA; sem isso a opção "Em breve" some para leitores de tela |
| D3 | Altura dos itens (desktop costuma ter 32–36 px) | **44 px** (`min-h-11`) |
| D4 | Destaque `surface-subtle` sobre branco: 1,07:1 | Contorno interno de 2 px em `focus-border` com teclado. **Superada pela Rev. 5** (destaque único, sem contorno) |
| D5 | "Sair" em vermelho? | **Cor neutra**: sair não é destrutivo e o vermelho da marca já é o de perigo (UI-01 D9) |
| D6 | Largura do menu | `sm` (192 px), `md` (256 px, cabe nome e cargo) e `trigger` (largura do gatilho) |

## 10. Especificação dos componentes

Ordem: tokens → `BaseDropdownMenu` → `Item` → `Separator` → `Label` → `RadioGroup` → `RadioItem` → lint → stories → testes.

### 10.1. `BaseDropdownMenu`

Raiz: junta `DropdownMenuRoot`, `DropdownMenuTrigger` (`as-child`), `DropdownMenuPortal` e `DropdownMenuContent`.

- Props: `v-model:open` (`boolean`, padrão `false`, opcional); `align` (`start`|`center`|`end`, padrão `end`, o menu cresce para a esquerda); `side` (`bottom`|`top`, padrão `bottom`, a Reka inverte na colisão); `width` (`sm`|`md`|`trigger`, padrão `md`); `modal` (padrão `false`, R4).
- Slots: `trigger` (recebe `{ open: boolean }`; deve ser **um único elemento** focável); `default` (conteúdo).
- Conteúdo: fundo `surface`, borda `border`, `rounded-xl`, `shadow-popover`, `p-1.5`; `side-offset` e `collision-padding` de 8 px; altura máxima `var(--reka-dropdown-menu-content-available-height)` com rolagem interna; `animate-popover-in` (`data-[state=open]`) e `animate-popover-out` (`data-[state=closed]`) a partir de `var(--reka-dropdown-menu-content-transform-origin)`; `motion-reduce:animate-none`.
- **Teclado** (fornecido pela Reka): clique, `Enter`, `Espaço` ou `↓` no gatilho abre e foca o primeiro item; `↓`/`↑` movem com `loop`; `Home`/`End` primeiro/último; letra foca o próximo item que começa com ela; `Enter`/`Espaço` aciona o item e fecha; `Esc` fecha e devolve o foco ao gatilho; `Tab` fecha e segue; clique fora fecha.
- **Elemento raiz:** a Reka não renderiza raiz própria. `inheritAttrs: false`, e as classes de posicionamento vão no elemento do slot `trigger`. O `index.test.ts` da UI-01 lista esta exceção com o motivo.

### 10.2. `BaseDropdownMenuItem`

- Props: `icon`; `to` (`RouteLocationRaw`, vira `RouterLink`); `href` (vira `<a>`); `disabled` (padrão `false`, focável e não acionável); `textValue` (padrão: texto do item, para a busca por letra). **No máximo um** entre `to` e `href`: com um deles usa `as-child` sobre `RouterLink`/`<a>` e o `Enter` navega como um clique; `href` externo segue o `BaseLink` (`target="_blank"`, `rel="noopener noreferrer"`, texto oculto "(abre em nova aba)").
- Evento `select`: item acionado (clique, `Enter`, `Espaço`); não emitido se `disabled`. Slots: `default` (texto); `trailing` (ex.: `BaseBadge`).
- **Desabilitado (D2):** não repassa `disabled` à Reka; recebe `aria-disabled="true"`, e o `select` é cancelado com `preventDefault()` (segue na navegação por setas, não executa, o menu não fecha). Implementação final na Rev. 3 (sem `data-disabled`).
- Visual: padrão `min-h-11`, `px-3`, `gap-3`, `rounded-md`, `text-sm text-text`, ícone de 16 px `text-muted`; destacado (`data-highlighted`) fundo `surface-subtle`, ícone `text-body` (substituído na Rev. 4); foco por teclado com contorno interno de 2 px em `focus-border` (D4, removido na Rev. 5); desabilitado opacidade 60%, `cursor-not-allowed`, destaque continua aparecendo.
- As classes dos estados ficam em `menu-styles.ts`, compartilhadas com o `RadioItem`.

### 10.3. `BaseDropdownMenuLabel`

Título de seção (`DropdownMenuLabel` da Reka); slot `default`. `px-3 pt-2 pb-1`, `text-xs font-semibold uppercase tracking-wider text-muted`; não focável (as setas o pulam). Cabeçalho mais rico (nome e cargo) é conteúdo livre no slot do menu (UI-03), sem componente próprio.

### 10.4. `BaseDropdownMenuSeparator`

`h-px bg-divider my-1.5 -mx-1.5` (borda a borda); `role="separator"` pela Reka.

### 10.5. `BaseDropdownMenuRadioGroup`

- Props: `v-model` (`string`); `label` (obrigatório); `disabled` (padrão `false`, desabilita todos os itens). Slots: `default` (os `RadioItem`); `aside` (à direita do título, selo "Em breve").
- Título com o visual do `Label`, `aside` na mesma linha à direita; título e `aside` no mesmo elemento, cujo id vai no `aria-labelledby` do grupo (anuncia "Tema, Em breve").
- `disabled` chega aos itens por `provide`/`inject` (`menu-context.ts`); com o grupo desabilitado o `v-model` não muda (o componente ignora o `update:modelValue` da Reka).

### 10.6. `BaseDropdownMenuRadioItem`

- Props: `value` (obrigatório); `icon` (`Sun`, `Moon`, `Monitor`); `disabled` (herdado do grupo, regra de D2). Mesmas classes de estado do `Item`.
- Opção marcada: ícone `Check` de 16 px em `text-primary` à direita, dentro do `DropdownMenuItemIndicator`; a Reka expõe `role="menuitemradio"` com `aria-checked`.

## 11. Ambiente de teste

A Reka posiciona o menu com o Floating UI. Complementos previstos no setup do Vitest, se ainda não existirem: `ResizeObserver` (classe vazia), `Element.prototype.scrollIntoView` e `hasPointerCapture`/`releasePointerCapture` (funções vazias). **Na implementação nenhum foi necessário e foram removidos (Rev. 3).** A Reka abre no `pointerdown`, não no `click`: os testes abrem pelo teclado (`keydown` `Enter` ou `ArrowDown` no gatilho) ou por `v-model:open`, montam com `attachTo: document.body` e procuram os itens em `document` (o conteúdo vai para o `<body>`).

## 12. Storybook

- Stories: "Padrão" (ações com ícones), "Com rótulos e separadores", "Itens desabilitados", "Grupo de opções", "Grupo desabilitado" (selo "Em breve"), "Itens de navegação" (`to` e `href`), "Alinhamentos" (`start`, `center`, `end`) e "Lista longa" (rolagem interna).
- Composição **"Menu do usuário"** com **dados fictícios** (cabeçalho com nome e cargo, grupo de tema desabilitado com "Em breve", separador, "Sair"): prévia para o design validar D1 antes da UI-03.
- O menu é teleportado para o `<body>`: as stories configuram o `@storybook/addon-a11y` para analisar o documento inteiro, e cada story começa com o menu aberto.

---

## 13. Critérios de aceite

- [x] `reka-ui` instalada na versão `^2.10.5`.
- [x] Nenhum arquivo fora de `shared/components/` importa de `reka-ui` (regra de lint ativa e passando).
- [x] As seis peças existem em `shared/components/BaseDropdownMenu/`, exportadas por `index.ts`.
- [x] `style.css` contém `--shadow-popover` e as animações da §7; os componentes não usam cores cruas.
- [x] O menu abre por clique, `Enter`, `Espaço` e `↓`, e fecha com `Esc` (foco volta ao gatilho), com `Tab`, com clique fora e ao acionar um item.
- [x] Setas, `Home`/`End` e busca por letra funcionam.
- [x] Itens desabilitados são alcançados pelas setas, têm `aria-disabled="true"`, não emitem `select` e não fecham o menu.
- [x] Grupo de opções desabilitado nunca altera o `v-model`.
- [x] Itens com `to` navegam pela rota; itens com `href` externo abrem em nova aba com `rel="noopener noreferrer"`.
- [x] Itens com 44 px de altura mínima.
- [x] Foco por teclado visível nos itens (D4).
- [x] Menu não modal por padrão: abrir o menu não trava a rolagem nem desloca o layout.
- [x] Animação desligada com `prefers-reduced-motion`.
- [x] Stories com todos os estados e `@storybook/addon-a11y` sem violações, analisando o documento inteiro.
- [x] `index.test.ts` registra a exceção do `BaseDropdownMenu` (sem elemento raiz próprio).

## 14. Casos de teste

Arquivo `BaseDropdownMenu.test.ts`, com `vitest` e `@vue/test-utils` (Spec 09).

| #  | Peça | Cenário | Resultado esperado |
|----|------|---------|--------------------|
| 01 | `BaseDropdownMenu` | Fechado | Gatilho com `aria-haspopup="menu"` e `aria-expanded="false"`; nenhum `role="menu"` no documento |
| 02 | `BaseDropdownMenu` | `Enter` no gatilho | `role="menu"` presente no `<body>`, `aria-expanded="true"`, foco no primeiro item |
| 03 | `BaseDropdownMenu` | `↓` no último item | Foco volta ao primeiro (`loop`) |
| 04 | `BaseDropdownMenu` | `Esc` com o menu aberto | Menu fecha e o foco volta ao gatilho |
| 05 | `BaseDropdownMenu` | `v-model:open` alterado de fora | Menu abre e fecha conforme o valor |
| 06 | `BaseDropdownMenu` | Slot `trigger` | Recebe `open` e reflete o estado |
| 07 | `BaseDropdownMenu` | Busca por letra: digitar "s" | Foco no item "Sair" |
| 08 | `BaseDropdownMenuItem` | Acionar com `Enter` | Emite `select` uma vez e fecha o menu |
| 09 | `BaseDropdownMenuItem` | `disabled`, navegar com setas | O item recebe foco e tem `aria-disabled="true"` |
| 10 | `BaseDropdownMenuItem` | `disabled`, acionar com `Enter` | Não emite `select`; o menu continua aberto |
| 11 | `BaseDropdownMenuItem` | Com `to` | Renderiza `<a>` com `href` da rota e `role="menuitem"`; `Enter` chama a navegação do router (histórico em memória) |
| 12 | `BaseDropdownMenuItem` | `href` externo | `target="_blank"`, `rel="noopener noreferrer"`, texto oculto de nova aba |
| 13 | `BaseDropdownMenuItem` | Com `icon` | Ícone com `aria-hidden="true"` |
| 14 | `BaseDropdownMenuRadioGroup` | Com `label` e slot `aside` | `role="group"` com `aria-labelledby` apontando para um elemento que contém o título e o texto do `aside` |
| 15 | `BaseDropdownMenuRadioItem` | `v-model="light"` | Item "Claro" com `role="menuitemradio"` e `aria-checked="true"`; os outros com `"false"` |
| 16 | `BaseDropdownMenuRadioItem` | Acionar "Escuro" | `v-model` passa a `dark` e o menu fecha |
| 17 | `BaseDropdownMenuRadioGroup` | `disabled`, acionar "Escuro" | `v-model` continua `light`; todos os itens com `aria-disabled="true"` |
| 18 | `BaseDropdownMenuLabel` | Navegar com setas | O rótulo nunca recebe foco |
| 19 | `BaseDropdownMenuSeparator` | Padrão | `role="separator"` |
