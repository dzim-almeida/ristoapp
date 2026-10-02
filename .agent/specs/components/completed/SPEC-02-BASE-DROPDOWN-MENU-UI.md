# Spec UI-02 — Menu suspenso (`BaseDropdownMenu`)

| Campo        | Valor                                                     |
|--------------|-----------------------------------------------------------|
| Status       | Concluída (2026-09-29) — revisão 5                        |
| Camada       | Frontend (Vue 3 + TypeScript + Tailwind 4)                |
| Dependências | Spec UI-01 (componentes primitivos e tokens), Spec 09 (ferramentas de teste) |
| Bloqueia     | Spec UI-03 (layout principal: menu do usuário no header) e os menus de ação das tabelas do `inventory` |
| Referência   | `.agent/docs/components/figma/` (links com `node-id` em `LINKS.md`) — "Layout (Light)" e "Header - TopBar (Light)". O Figma mostra só o **gatilho** (avatar vermelho do header); o menu aberto não foi desenhado (ver D1) |

> **Revisão 5 (2026-09-29) — um só destaque para teclado e mouse (pedido do usuário):** o contorno interno cinza de foco por teclado (D4, `focus-border`) somava-se à borda vermelha do destaque e deixava a borda inconsistente. Ele sai, e o item destacado tem o mesmo visual com teclado e com mouse: fundo `highlight`, borda `highlight-border` e texto e ícone em `brand`. Não há estilo próprio de `:focus-visible`: a Reka foca o item também no hover do mouse, e o Chrome mantém o `:focus-visible` depois do uso do teclado, então um estilo só de teclado apareceria para o mouse de forma imprevisível (conferido no navegador). O foco continua visível pela mudança de cor do texto e do ícone, pelo fundo e pela borda. Axe sem violações.
>
> **Revisão 4 (2026-09-29) — destaque dos itens e cursor (validação do design V1, decisões do usuário):** (1) O destaque do item (mouse e teclado, `data-highlighted`) passa de `surface-subtle` para o vermelho da marca com opacidade baixa: fundo `highlight` (`primary` a 8%) e borda `highlight-border` (`primary` a 20%), tokens novos em `style.css`; o texto e o ícone passam à cor `brand` (`#D40505`), com transição de cor (desligada com movimento reduzido). O item tem borda transparente fora do destaque, para não mudar de tamanho (continua com 44 px). (2) **Exceção à D10 da UI-01** (`brand` só no logotipo): a pedido do usuário, e porque é a cor que passa no contraste: `brand` sobre o fundo a 8% dá 4,86:1; `primary` daria 4,27:1, abaixo de 4,5:1 para 14 px (conferido no navegador). (3) O contorno de foco por teclado (D4) continuava; saiu na revisão 5. (4) **Cursor:** itens com `cursor-pointer` (`not-allowed` quando desabilitados). O Tailwind 4 dá aos botões o cursor de seta; uma regra de base no `style.css` devolve o `pointer` a todo `button` habilitado (vale para `BaseButton`, `BaseIconButton`, o olho do `BasePasswordInput` e os gatilhos de menu); os utilitários `cursor-not-allowed` e `cursor-wait` continuam vencendo. (5) Os mesmos tokens valem para os itens de navegação da UI-03 (revisão 4).
>
> **Revisão 3 (2026-09-29) — implementação:**
> (1) **Item desabilitado (D2), conferido no navegador:** o item usa `as-child` da Reka sobre o próprio elemento (`div`, `RouterLink` ou `a`), que recebe `aria-disabled="true"`; no `as-child`, os atributos do elemento vencem os da Reka. O item **não** recebe `data-disabled`: a Reka usa esse atributo para pular itens nas setas. O estilo de desabilitado usa `aria-disabled:` do Tailwind. O `select` é cancelado com `preventDefault()`, e o menu continua aberto. Um item desabilitado com `to`/`href` é renderizado como `div`, para nunca navegar.
> (2) **Grupo de opções:** o `DropdownMenuRadioItem` da Reka troca o valor mesmo com o `select` cancelado. Por isso, cada opção desabilitada se registra no grupo (`menu-context.ts`), e o grupo ignora a mudança para essas opções, além de ignorar tudo quando está `disabled`. Caso de teste a mais: opção desabilitada num grupo habilitado.
> (3) **`index.test.ts`:** além da exceção do `BaseDropdownMenu` (sem raiz própria), as cinco peças internas saem do teste genérico porque só renderizam dentro de um menu aberto (injetam o contexto da Reka). O `BaseDropdownMenu.test.ts` confere que elas repassam classes à raiz. A contagem passa de 13 para 19 exportações.
> (4) **Complementos do jsdom (§11):** nenhum dos quatro se mostrou necessário (os testes abrem o menu pelo teclado e a Reka confere a existência das APIs). Foram removidos, e com eles o arquivo de setup (a revisão 2, item 2, fica sem efeito). A Reka devolve o foco ao gatilho num `setTimeout`: o caso 04 espera com `vi.waitFor`.
> (5) **Lint:** a mensagem da regra fica em inglês (texto para quem desenvolve, `AGENT.md` §7).
> (6) **Stories:** o addon de acessibilidade analisa o `body` sem as regras de página (`region`, `landmark-one-main`, `page-has-heading-one`). Na "Lista longa", `scrollable-region-focusable` é desligada: falso positivo, porque as setas movem o foco e a Reka rola o item focado (conferido: `End` foca o último item e rola a lista). Axe sem violações nas nove stories.
> (7) **Testes a mais:** abertura com `Espaço` e `↓` (critério de aceite). Conferidos no navegador: altura de 44 px, largura de 256 px, página sem trava de rolagem, abertura por clique, fechamento com clique fora, `Tab` e clique no item. O movimento reduzido foi conferido pela classe `motion-reduce:animate-none` no conteúdo; o teste com a preferência ativada no sistema fica no roteiro manual da Etapa 5 do plano.
>
> **Revisão 2 (2026-09-29) — confirmações da Etapa 0 (decisões do usuário):** (1) **ESLint:** o projeto não tinha configuração do ESLint nem script `lint` (as dependências estavam instaladas). Entram um `frontend/eslint.config.js` **mínimo** (parser de Vue e TypeScript e só a regra `no-restricted-imports` da §6) e o script `"lint": "eslint ."`. Regras gerais de estilo ficam fora do escopo: ligá-las acusaria o código existente. (2) **Setup do Vitest:** não existia arquivo de setup; a configuração de teste está no `vite.config.ts`. Entram `frontend/src/test-setup.ts` com os complementos da §11 e `setupFiles` no `vite.config.ts`. (3) A `reka-ui@2.10.5` já estava no `package.json` e instalada.
>
> **Revisão 1 (2026-09-29) — caminho das referências (usuário):** os frames do Figma ficam em `.agent/docs/components/figma/`, e não em `.agent/docs/layout/figma/` (pasta que não existe). Corrigido na linha "Referência".
>
> **Numeração:** esta spec ocupa o número UI-02, que a UI-01 reservava para o Select. Os componentes futuros andam uma posição (Select passa a ser UI-04, e assim por diante). A UI-03 é o layout principal.

---

## 1. Objetivo

Criar o menu suspenso do RistoApp em `shared/components/BaseDropdownMenu/`: um botão que abre uma lista de ações ou opções, com navegação completa por teclado, foco gerenciado e o visual dos tokens da UI-01. O primeiro uso é o menu do usuário no header (UI-03): nome e cargo, tema (desabilitado, "Em breve") e "Sair". O mesmo componente atende os menus de ação ("Editar", "Duplicar", "Excluir") que as tabelas do `inventory` vão pedir.

## 2. Escopo

**Dentro do escopo**
- Dependência nova: `reka-ui` (base headless do comportamento e da acessibilidade).
- Seis componentes: `BaseDropdownMenu`, `BaseDropdownMenuItem`, `BaseDropdownMenuLabel`, `BaseDropdownMenuSeparator`, `BaseDropdownMenuRadioGroup` e `BaseDropdownMenuRadioItem`.
- Itens de ação, itens de navegação (rota interna ou endereço externo), grupos de opção única (radio) e itens desabilitados.
- Tokens novos: sombra de elemento flutuante e animação de abertura.
- Regra de lint que impede importar `reka-ui` fora de `shared/components/`.
- Stories, testes unitários e ajustes do ambiente de teste para o jsdom.

**Fora do escopo**
- Submenus, itens de checkbox, campo de busca dentro do menu (`DropdownMenuFilter`) e atalhos de teclado exibidos no item. A Reka UI já tem as peças; entram quando uma tela precisar.
- Menu de contexto (clique direito).
- A composição do menu do usuário e o gatilho com avatar (Spec UI-03).
- A troca de tema funcionando (a opção só aparece, desabilitada).
- Tema escuro (os tokens ficam preparados, como na UI-01).

---

## 3. Inventário: o que o menu precisa atender

| Uso | Onde | Peças |
|-----|------|-------|
| Cabeçalho com nome e cargo do usuário | Menu do usuário (UI-03) | Conteúdo livre no slot do menu, não focável |
| Grupo "Tema" com Claro / Escuro / Sistema e selo "Em breve" | Menu do usuário (UI-03) | `BaseDropdownMenuRadioGroup` (`disabled`) + `BaseDropdownMenuRadioItem` + `BaseBadge` |
| "Sair" levando à rota de logout | Menu do usuário (UI-03) | `BaseDropdownMenuItem` com `to` |
| Linha entre grupos | Menu do usuário | `BaseDropdownMenuSeparator` |
| "Editar", "Duplicar", "Excluir" numa linha de tabela | `inventory` (futuro) | `BaseDropdownMenuItem` com `@select` |
| Título de uma seção do menu | Menus maiores (futuro) | `BaseDropdownMenuLabel` |

---

## 4. Recomendações

| # | Recomendação | Motivo |
|---|--------------|--------|
| R1 | **Comportamento da Reka UI, visual nosso.** A Reka UI é headless: não traz estilo, só o comportamento e a acessibilidade do padrão *Menu Button* do WAI-ARIA (foco móvel entre itens, setas, Home/End, busca por letra, Esc, clique fora, posicionamento com detecção de colisão) | Um menu acessível tem muitos detalhes difíceis de acertar e de testar. Escrever do zero daria mais código para manter, com risco maior de erro de foco e de teclado. O visual continua 100% nos tokens da UI-01 |
| R2 | **A Reka UI fica escondida atrás dos componentes `Base*`.** Só arquivos em `shared/components/` importam de `reka-ui`, e uma regra de lint garante isso | Mesmo motivo da R7 da UI-01: se cada tela montar o próprio menu com as peças da Reka, o sistema perde a consistência. E, se um dia a biblioteca for trocada, a troca fica restrita a uma pasta |
| R3 | **API por composição** (componentes aninhados no slot), e não por uma lista de itens em prop | O menu do usuário mistura cabeçalho livre, grupo de opções com selo e link de logout. Uma prop `items` precisaria de um tipo para cada caso e ainda assim limitaria. A composição segue o estilo de `BaseField` + `BaseInput` |
| R4 | **Menu não modal por padrão** (`modal: false`) | O modo modal da Reka trava a rolagem da página e bloqueia os cliques fora. Travar a rolagem esconde a barra de rolagem e faz o layout "pular" alguns pixels ao abrir o menu. Um menu de header não precisa disso: clicar fora fecha o menu do mesmo jeito. A prop `modal` continua disponível para casos específicos |
| R5 | **Itens desabilitados continuam focáveis** (ver D2) | É a recomendação do WAI-ARIA para menus. Se o item for pulado pelas setas, quem usa leitor de tela nunca descobre que a opção de tema existe |
| R6 | **Área de toque de 44 px nos itens** | Mesma regra da UI-01 (R5 e D1). O menu do usuário será usado no tablet da cozinha |
| R7 | **Gatilho recebido por slot, não criado pelo menu.** O menu envolve o elemento do slot `trigger` (`as-child` da Reka), que pode ser um `BaseButton`, o botão do avatar da UI-03 ou qualquer botão com um único elemento raiz | O menu não precisa saber a aparência do gatilho. O `index.test.ts` da UI-01 já garante que os componentes base têm um único elemento raiz, o que o `as-child` exige |

---

## 5. Dependências novas

```bash
npm install reka-ui@^2.10.5
```

| Pacote | Uso | Observação |
|--------|-----|------------|
| `reka-ui` | Comportamento e acessibilidade do menu | Sucessora da Radix Vue, mantida pela mesma equipe. Versão atual conferida na documentação oficial em 2026-09-29: **2.10.5**. A 2.10.1 corrigiu a saída do foco com Tab em menu não modal, justamente o modo que esta spec adota (R4). Sem estilo próprio e com *tree-shaking*: só as peças importadas entram no pacote final |

**Não é preciso o `ConfigProvider` da Reka.** Ele serve para SSR (ids estáveis entre servidor e navegador) e para direção de leitura; o RistoApp é uma SPA em português.

---

## 6. Estrutura de arquivos

As seis peças só fazem sentido juntas, então ficam numa pasta só, com uma story e um arquivo de teste. É uma exceção à regra de "uma pasta por componente" da UI-01, do mesmo tipo do `field-context.ts` do `BaseField`.

```
frontend/
├── eslint.config.*                       # ALTERAR — restringir o import de reka-ui (R2)
└── src/
    ├── <setup do Vitest da Spec 09>      # ALTERAR — complementos do jsdom (§11)
    └── shared/
        ├── assets/
        │   └── style.css                 # ALTERAR — tokens da §7
        └── components/
            ├── index.ts                  # ALTERAR — exportar as seis peças
            ├── index.test.ts             # ALTERAR — exceção do elemento raiz (§10.1)
            └── BaseDropdownMenu/
                ├── BaseDropdownMenu.vue
                ├── BaseDropdownMenuItem.vue
                ├── BaseDropdownMenuLabel.vue
                ├── BaseDropdownMenuSeparator.vue
                ├── BaseDropdownMenuRadioGroup.vue
                ├── BaseDropdownMenuRadioItem.vue
                ├── menu-context.ts       # provide/inject: estado "desabilitado" do grupo radio
                ├── menu-styles.ts        # classes compartilhadas pelos itens
                ├── BaseDropdownMenu.stories.ts
                └── BaseDropdownMenu.test.ts
```

As telas importam de `@/shared/components`, como os demais:

```ts
import { BaseDropdownMenu, BaseDropdownMenuItem, BaseDropdownMenuSeparator } from '@/shared/components'
```

**Regra de lint** (`no-restricted-imports`):

```js
{
  files: ['src/**/*.{ts,vue}'],
  ignores: ['src/shared/components/**'],
  rules: {
    'no-restricted-imports': ['error', {
      paths: [{ name: 'reka-ui', message: 'Use os componentes Base* de @/shared/components (Spec UI-02, R2).' }],
    }],
  },
}
```

---

## 7. Tokens de design — `shared/assets/style.css`

Acrescentados ao bloco `@theme` existente:

```css
@theme {
  /* Elementos flutuantes (menu, e no futuro popover e tooltip): mais marcada que
     a do cartão, porque o menu fica sobre o conteúdo e precisa se destacar dele */
  --shadow-popover: 0 12px 32px -8px rgb(15 23 42 / 0.16), 0 2px 6px rgb(15 23 42 / 0.06);

  /* Abertura e fechamento do menu */
  --animate-popover-in: popover-in 120ms ease-out;
  --animate-popover-out: popover-out 90ms ease-in;

  @keyframes popover-in {
    from { opacity: 0; transform: scale(0.96); }
    to   { opacity: 1; transform: scale(1); }
  }
  @keyframes popover-out {
    from { opacity: 1; transform: scale(1); }
    to   { opacity: 0; transform: scale(0.96); }
  }
}
```

- **Cores:** nenhuma cor nova. O menu usa `surface`, `border`, `divider`, `surface-subtle`, `text`, `text-body`, `text-muted`, `focus-border` e `primary`, todos da UI-01.
- **Raios:** o menu usa `rounded-xl` (12 px), como campos e botões. Os itens, que ficam 6 px para dentro (`p-1.5`), usam `rounded-md` (6 px): raio interno = raio externo − espaçamento. Assim as curvas ficam concêntricas.
- **Camada (`z-index`):** `z-50` do próprio Tailwind. A tabela completa de camadas do layout (header, gaveta, fundo escurecido, menu) é definida na UI-03.

---

## 8. Convenções

Valem todas as convenções da §8 da UI-01 (props com `interface` e `withDefaults`, ícones como componente, ids com `useId()`, foco só com teclado, tokens semânticos, classes de fora só para posicionamento). Além delas:

- **Tipos exportados:** `DropdownMenuAlign`, `DropdownMenuWidth` e `DropdownMenuItemTo` (união discriminada de `to`/`href`, a mesma técnica do `BaseLink`, com as props desestruturadas em vez de `withDefaults`; ver revisão 4 da UI-01, item 4).
- **Ícones dos itens são decorativos** (`aria-hidden="true"`): o texto do item já diz o que ele faz.
- **O gatilho precisa de nome acessível.** Um gatilho só de ícone (o avatar) recebe `aria-label` de quem usa (UI-03). A Reka acrescenta `aria-haspopup="menu"`, `aria-expanded` e `aria-controls` sozinha.
- **O menu é teleportado para o `<body>`** (`DropdownMenuPortal`). Assim ele não é cortado por um `overflow: hidden` do header ou da sidebar, e o `z-index` não depende de onde o gatilho está.

---

## 9. Divergências e decisões a validar com o design

| # | Divergência | Medida | Decisão adotada |
|---|-------------|--------|-----------------|
| D1 | O menu aberto não foi desenhado | O Figma mostra só o gatilho | Visual derivado dos tokens da UI-01 (§10.2). **Decisão do design:** validar pela story "Menu do usuário" antes da UI-03 |
| D2 | Item desabilitado: focável ou não | A Reka, por padrão, pula itens `disabled` nas setas | **Focável e não acionável** (`aria-disabled="true"`), como recomenda o WAI-ARIA para menus. Sem isso, a opção de tema "Em breve" fica invisível para quem usa leitor de tela |
| D3 | Altura dos itens | Menus de desktop costumam ter 32–36 px | **44 px** (`min-h-11`), a mesma área de toque de D1 da UI-01 e dos itens da sidebar (UI-03) |
| D4 | Destaque do item com pouco contraste | `surface-subtle` (`#F1F5F9`) sobre branco: 1,07:1 | O destaque por fundo vale para o mouse. Com teclado, o item também ganha um contorno interno de 2 px em `focus-border`, o mesmo tom de foco neutro da UI-01 (D7) |
| D5 | "Sair" em vermelho? | Muitos sistemas pintam "Sair" de vermelho | **Cor neutra.** Sair não é destrutivo, e o vermelho da marca já é a cor de perigo (D9 da UI-01). Ações destrutivas usam confirmação em diálogo |
| D6 | Largura do menu | — | Duas larguras fixas: `sm` (192 px) e `md` (256 px, cabe nome e cargo). Mais a opção `trigger` (largura do gatilho), para quando o gatilho for largo |

---

## 10. Especificação dos componentes

Ordem sugerida de implementação: tokens (§7) → `BaseDropdownMenu` → `BaseDropdownMenuItem` → `BaseDropdownMenuSeparator` → `BaseDropdownMenuLabel` → `BaseDropdownMenuRadioGroup` → `BaseDropdownMenuRadioItem` → regra de lint → stories → testes.

### 10.1. `BaseDropdownMenu`

Raiz do menu: junta `DropdownMenuRoot`, `DropdownMenuTrigger` (com `as-child`), `DropdownMenuPortal` e `DropdownMenuContent`.

| Prop / model | Tipo | Padrão | Descrição |
|--------------|------|--------|-----------|
| `v-model:open` | `boolean` | `false` | Aberto ou fechado. Opcional: sem ele, o menu controla o próprio estado |
| `align` | `'start' \| 'center' \| 'end'` | `'end'` | Alinhamento com o gatilho. `end` é o do header: o menu cresce para a esquerda e não sai da tela |
| `side` | `'bottom' \| 'top'` | `'bottom'` | Lado preferido. Havendo colisão com a borda da tela, a Reka inverte sozinha |
| `width` | `'sm' \| 'md' \| 'trigger'` | `'md'` | 192 px, 256 px ou a largura do gatilho (D6) |
| `modal` | `boolean` | `false` | Ver R4 |

| Slot | Uso |
|------|-----|
| `trigger` | O gatilho. Recebe `{ open: boolean }`, para o gatilho mudar de aparência quando o menu está aberto. Deve ser **um único elemento** focável |
| `default` | O conteúdo do menu |

**Visual do conteúdo:**
- Fundo `surface`, borda `border`, `rounded-xl`, `shadow-popover`, espaçamento interno `p-1.5`.
- Distância do gatilho: 8 px (`side-offset`). Distância mínima das bordas da tela: 8 px (`collision-padding`).
- Altura máxima: `var(--reka-dropdown-menu-content-available-height)`, com rolagem interna. Num celular deitado, o menu nunca passa da tela.
- Animação: `animate-popover-in` com `data-[state=open]` e `animate-popover-out` com `data-[state=closed]`, a partir de `var(--reka-dropdown-menu-content-transform-origin)` (o menu "sai" do gatilho). Com `prefers-reduced-motion`, sem animação (`motion-reduce:animate-none`).

**Comportamento** (todo fornecido pela Reka, conferido nos testes):

| Tecla / ação | Resultado |
|--------------|-----------|
| Clique, `Enter`, `Espaço` ou `↓` no gatilho | Abre o menu e foca o primeiro item |
| `↓` / `↑` | Próximo / anterior, voltando ao início no fim (`loop`) |
| `Home` / `End` | Primeiro / último item |
| Letra | Foca o próximo item que começa com ela |
| `Enter` / `Espaço` num item | Aciona o item e fecha o menu |
| `Esc` | Fecha o menu e devolve o foco ao gatilho |
| `Tab` | Fecha o menu e segue para o próximo elemento da página |
| Clique fora | Fecha o menu |

**Elemento raiz:** a raiz da Reka não renderiza elemento próprio; o que aparece na página é o gatilho do slot e o conteúdo teleportado. Por isso o `BaseDropdownMenu` usa `inheritAttrs: false`, e as classes de posicionamento vão direto no elemento do slot `trigger`. O `index.test.ts` da UI-01 passa a listar esta exceção com o motivo.

```vue
<BaseDropdownMenu align="end">
  <template #trigger>
    <BaseButton variant="secondary" :trailing-icon="ChevronDown">Ações</BaseButton>
  </template>

  <BaseDropdownMenuItem :icon="Pencil" @select="edit">Editar</BaseDropdownMenuItem>
  <BaseDropdownMenuItem :icon="Copy" @select="duplicate">Duplicar</BaseDropdownMenuItem>
</BaseDropdownMenu>
```

### 10.2. `BaseDropdownMenuItem`

| Prop | Tipo | Padrão | Descrição |
|------|------|--------|-----------|
| `icon` | `Component` | — | Ícone à esquerda |
| `to` | `RouteLocationRaw` | — | Rota interna: o item vira um `RouterLink` |
| `href` | `string` | — | Endereço externo: o item vira um `<a>` |
| `disabled` | `boolean` | `false` | Focável e não acionável (D2) |
| `textValue` | `string` | texto do item | Texto usado na busca por letra, quando o conteúdo não for só texto |

| Evento | Quando |
|--------|--------|
| `select` | O item foi acionado (clique, `Enter` ou `Espaço`). Não é emitido quando `disabled` |

| Slot | Uso |
|------|-----|
| `default` | Texto do item |
| `trailing` | Elemento à direita (ex.: um `BaseBadge`) |

- **No máximo um** entre `to` e `href` (erro de tipo se vierem os dois). Com um deles, o item usa `as-child` da Reka sobre `RouterLink` ou `<a>`, e o `Enter` navega como um clique. Um `href` para outro domínio segue as regras do `BaseLink`: `target="_blank"`, `rel="noopener noreferrer"` e o texto oculto "(abre em nova aba)".
- **Desabilitado (D2):** a prop **não** é repassada ao `disabled` da Reka. O item recebe `aria-disabled="true"` e `data-disabled`, e o `select` da Reka é cancelado com `event.preventDefault()`. Assim o item continua na navegação por setas, não executa nada e o menu não fecha. **Conferir no navegador** que a Reka mantém o foco no item (a documentação só descreve o `disabled` nativo dela).

**Visual:**

| Estado | Visual |
|--------|--------|
| Padrão | `min-h-11`, `px-3`, `gap-3`, `rounded-md`, texto `text-sm text-text`, ícone de 16 px em `text-muted` |
| Destacado (mouse ou teclado, `data-highlighted`) | Fundo `surface-subtle`, ícone `text-body` |
| Foco por teclado | Além do destaque, contorno interno de 2 px em `focus-border` (D4) |
| Desabilitado | Opacidade 60%, cursor `not-allowed`. O destaque continua aparecendo, para o usuário ver onde o foco está |

As classes dos estados ficam em `menu-styles.ts`, usadas também pelo `BaseDropdownMenuRadioItem`, para os dois tipos de item nunca ficarem diferentes.

### 10.3. `BaseDropdownMenuLabel`

Título de uma seção do menu. Envolve o `DropdownMenuLabel` da Reka.

| Slot | Uso |
|------|-----|
| `default` | Texto do título |

- Visual: `px-3 pt-2 pb-1`, `text-xs font-semibold uppercase tracking-wider text-muted` (mesmo estilo do rótulo do `BaseField`, em `text-muted` por ser secundário).
- Não é focável: as setas o pulam, como define a Reka.
- Para um cabeçalho mais rico (nome e cargo do usuário), quem usa escreve o conteúdo direto no slot do menu (UI-03). O cabeçalho não é item e não precisa de componente próprio.

### 10.4. `BaseDropdownMenuSeparator`

Linha entre grupos: `h-px bg-divider my-1.5 -mx-1.5` (a linha vai de borda a borda do menu). A Reka aplica `role="separator"`.

### 10.5. `BaseDropdownMenuRadioGroup`

Grupo de opções em que só uma fica marcada (ex.: tema).

| Prop / model | Tipo | Padrão | Descrição |
|--------------|------|--------|-----------|
| `v-model` | `string` | — | Valor marcado |
| `label` | `string` | — | Título do grupo (obrigatório) |
| `disabled` | `boolean` | `false` | Desabilita todos os itens do grupo |

| Slot | Uso |
|------|-----|
| `default` | Os `BaseDropdownMenuRadioItem` |
| `aside` | Elemento à direita do título (o selo "Em breve") |

- O título tem o visual do `BaseDropdownMenuLabel`, com o slot `aside` na mesma linha e alinhado à direita.
- **Nome acessível do grupo:** o título e o `aside` ficam no mesmo elemento, cujo id vai no `aria-labelledby` do grupo. O leitor de tela anuncia "Tema, Em breve" ao entrar no grupo.
- **`disabled` do grupo:** chega aos itens por `provide`/`inject` (`menu-context.ts`). Com o grupo desabilitado, o `v-model` não muda em hipótese nenhuma: o componente ignora o `update:modelValue` da Reka, mesmo que um item emita.

### 10.6. `BaseDropdownMenuRadioItem`

| Prop | Tipo | Padrão | Descrição |
|------|------|--------|-----------|
| `value` | `string` | — | Valor da opção (obrigatório) |
| `icon` | `Component` | — | Ícone à esquerda (ex.: `Sun`, `Moon`, `Monitor`) |
| `disabled` | `boolean` | herdado do grupo | Mesma regra de D2 |

- Mesmas classes de estado do `BaseDropdownMenuItem` (`menu-styles.ts`).
- A opção marcada mostra o ícone `Check` de 16 px em `text-primary`, à direita, dentro do `DropdownMenuItemIndicator`. A marca não depende só da cor: é um ícone, e a Reka expõe `role="menuitemradio"` com `aria-checked`.

```vue
<BaseDropdownMenuRadioGroup v-model="theme" label="Tema" disabled>
  <template #aside>
    <BaseBadge>Em breve</BaseBadge>
  </template>
  <BaseDropdownMenuRadioItem value="light" :icon="Sun">Claro</BaseDropdownMenuRadioItem>
  <BaseDropdownMenuRadioItem value="dark" :icon="Moon">Escuro</BaseDropdownMenuRadioItem>
  <BaseDropdownMenuRadioItem value="system" :icon="Monitor">Sistema</BaseDropdownMenuRadioItem>
</BaseDropdownMenuRadioGroup>
```

---

## 11. Ambiente de teste

A Reka posiciona o menu com o Floating UI, que usa APIs do navegador ausentes no jsdom. O arquivo de setup do Vitest (Spec 09) ganha os complementos abaixo, só se ainda não existirem:

| Complemento | Por quê |
|-------------|---------|
| `ResizeObserver` (classe vazia) | O posicionamento observa o tamanho do gatilho e do conteúdo |
| `Element.prototype.scrollIntoView` (função vazia) | A Reka rola o item focado para a área visível |
| `Element.prototype.hasPointerCapture` e `releasePointerCapture` (funções vazias) | Usados no tratamento de ponteiro dos itens |

**Como abrir o menu nos testes:** a Reka abre no `pointerdown`, e não no `click`. Nos testes, o menu é aberto pelo teclado (`keydown` `Enter` ou `ArrowDown` no gatilho) ou pelo `v-model:open`. Como o conteúdo vai para o `<body>`, os testes montam com `attachTo: document.body` e procuram os itens em `document`.

Se algum complemento se mostrar desnecessário na implementação, ele é removido e isso fica registrado numa revisão desta spec.

---

## 12. Storybook

- Stories: "Padrão" (ações com ícones), "Com rótulos e separadores", "Itens desabilitados", "Grupo de opções", "Grupo desabilitado" (com o selo "Em breve"), "Itens de navegação" (`to` e `href`), "Alinhamentos" (`start`, `center`, `end`) e "Lista longa" (rolagem interna).
- Story de composição **"Menu do usuário"**, com **dados fictícios**: cabeçalho com nome e cargo, grupo de tema desabilitado com o selo "Em breve", separador e "Sair". É a prévia para o design validar D1 antes da UI-03.
- **Acessibilidade:** como o menu é teleportado para o `<body>`, fora do elemento raiz da story, as stories do menu configuram o `@storybook/addon-a11y` para analisar o documento inteiro, e cada story começa com o menu aberto. Sem isso, o axe não enxerga o conteúdo do menu.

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