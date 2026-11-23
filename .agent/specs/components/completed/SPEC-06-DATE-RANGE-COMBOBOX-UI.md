# Spec UI-06 — Período com calendário, busca com sugestões e painel lateral de formulário (Light)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-13) |
| Camada       | Frontend (Vue 3 + TypeScript + Tailwind 4) |
| Dependências | UI-01 (`BaseInput`, `BaseField`, tokens), UI-02 (`reka-ui`), UI-03 (`BaseDrawer`), UI-05 |
| Bloqueia     | Transactions 05, Transactions 06 |
| Referência   | [acordo do `transactions`](../../../docs/transactions/ACORDO.md) decisões 30, 31, 34 e 37; Figma `Movimentações (Light)` (`317-1186`), `Entrada de Estoque` (`317-585`) e `Saída de Estoque` (`317-2`) ([`LINKS.md`](../../../docs/transactions/figma/LINKS.md)) |

> **Revisão 1 (2026-10-13) — implementação:** (1) **Moldura:** o `BaseCombobox` e o gatilho do `BaseDateRangePicker` usam a mesma moldura do `BaseInput` e do `BaseSelect` (44 px, `rounded-xl`), não "38 px, raio 8 px" da §6.3, que não bate com o `BaseInput` atual. (2) Os dias da semana pedem `weekday-format="short"` (o padrão da Reka é `narrow`, "D", "S"…); o ponto do pt-BR ("dom.") sai na exibição. (3) O texto do campo do combobox é da Reka (`display-value`): o componente não recebe o texto pelo `model-value` do campo, só ouve o que é digitado; digitar sobre uma escolha a desfaz. (4) As duas raízes da Reka não têm elemento: os componentes ficam dentro de um `<div>` (as classes de posição chegam nele, como no `BaseSelect`). (5) Teclado e axe nas stories ficam para a verificação final da série, junto com as telas (decisão do usuário sobre o navegador, 2026-10-13).

> **Revisão 2 (2026-10-13) — Transactions 05:** `BaseDateRangePicker` ganhou a prop `label` (nome acessível fora de um `BaseField`, como no `BaseSelect`). A Reka escreve o próprio `aria-label` no gatilho (o período formatado), então o nome vai por `aria-labelledby` (rótulo + período). Os dois componentes voltaram ao estilo do projeto (aspas simples, sem ponto e vírgula): um `prettier` com a configuração padrão os tinha reformatado.

> **Revisão 3 (2026-10-13) — verificação final da série transactions:** o calendário do `BaseDateRangePicker` passa `calendar-label="Calendário do período"`: sem ele, a Reka nomeava o calendário em inglês ("Event Date, outubro de 2026") para leitores de tela. Teste em `BaseDateRangePicker.test.ts`.

> **Revisão 4 (2026-10-14) — Transactions 09:** o `BaseDrawer` ganhou `width="xl"` (500 px; `w-125`/`sm:w-125`), para o alternador de preço por embalagem caber no modal "Nova Movimentação" (decisão do usuário). O painel de detalhes continua com `lg` (460 px).

> **Revisão 5 (2026-10-14) — UI-07:** o `BaseDrawer` `panel` abre com o foco no próprio painel (`tabindex="-1"`): a dica "Fechar" não abre mais sozinha; ela aparece ao passar o mouse e no foco pelo Tab.

> **Revisão 6 (2026-11-20) — Sales 13:** o `BaseCombobox` ganhou, sem mudar o uso atual: `group` e `disabled` na opção (cabeçalho por grupo de opções seguidas, com `ComboboxGroup`/`ComboboxLabel`; a opção desabilitada fica visível, com `aria-disabled`, e não é escolhida), o espaço `option` (conteúdo da opção; o padrão segue nome e descrição), o espaço `status` (substitui a lista: erro com "Tentar novamente") e a prop `searchOnly` (busca e ação: nada fica escolhido no campo, a lista abre ao clicar sem texto, o campo mostra o termo da tela e o X, "Limpar busca", limpa só o termo). Mudança em `shared` aprovada pelo usuário em 2026-11-20. Testes e story `SearchOnlyGrouped`.

> **Revisão 7 (2026-11-20) — verificação final da série `sales`:** quando as opções mudam com a lista aberta, o `BaseCombobox` destaca de novo a primeira (`highlightFirstItem` da Reka). A Reka só destaca sozinha quando a lista estava vazia: um termo que trocava as opções deixava o destaque numa opção removida e o Enter não fazia nada (busca do registro manual, Sales 13). Teste em `BaseCombobox.test.ts`.

---

## 1. Objetivo

Três peças de interface que a página de Movimentações e o modal de lançamento precisam e que ainda não existem:

- **`BaseDateRangePicker`**: período "Personalizado" com calendário em português, início e fim (decisão 31).
- **`BaseCombobox`**: campo de busca com sugestões carregadas pela tela (busca do insumo, decisão 34).
- **`BaseDrawer` com variante de painel**: painel lateral largo, com subtítulo, rolagem no corpo e rodapé fixo para os botões (modal "Nova Movimentação" e "Detalhes do lançamento", decisões 30 e 34).

## 2. Escopo

**Dentro do escopo**
- Os dois componentes novos e a variante `panel` do `BaseDrawer`, com testes e stories.
- `@internationalized/date` declarado no `package.json`, se o teste descartável da §6.1 mostrar que o código precisa importá-lo (instalação autorizada pela decisão 37).

**Fora do escopo**
- Uso nas telas: Transactions 05 e 06.
- Atalhos de período ("Hoje", "Últimos 7 dias"...): ficam no `BaseSelect` da tela (Transactions 05).

## 3. Inventário do Figma

| Frame | O que importa aqui | Sobra de design |
|-------|--------------------|-----------------|
| `Entrada de Estoque` / `Saída de Estoque` (`317-585`, `317-2`) | Painel à direita com 460 px (x 820 → 1280), título "Nova Movimentação", subtítulo de duas linhas, X no canto superior direito, corpo rolável, botões no rodapé ("Confirmar Movimentação" / "Cancelar Operação") | Barra de rolagem horizontal do mock |
| Campo "Insumo / Mercadoria" | Ícone de lupa à esquerda, texto "Filé Mignon Grill (Peça Limpa) - PROD-0012", ponto verde à direita | O ponto verde (sem significado definido; não entra) |
| `Movimentações (Light)` (`317-1186`) | Não desenha calendário ("Filtros Avançados") | O calendário é desenhado pelo agente (decisão 8 do `inventory`), no estilo do `BaseSelect` |

## 4. Estrutura de arquivos

| Arquivo | Ação | O quê |
|---------|------|-------|
| `shared/components/BaseDrawer/BaseDrawer.vue` | alterar | Prop `variant`, largura `lg`, prop `description`, slot `footer` (§6.2) |
| `shared/components/BaseDrawer/BaseDrawer.test.ts`, `BaseDrawer.stories.ts` | alterar | Casos e story da variante `panel` |
| `shared/components/BaseCombobox/BaseCombobox.vue` | criar | §6.3 |
| `shared/components/BaseCombobox/BaseCombobox.test.ts`, `BaseCombobox.stories.ts` | criar | |
| `shared/components/BaseDateRangePicker/BaseDateRangePicker.vue` | criar | §6.4 |
| `shared/components/BaseDateRangePicker/BaseDateRangePicker.test.ts`, `BaseDateRangePicker.stories.ts` | criar | |
| `shared/components/index.ts` | alterar | Exporta os dois componentes e os tipos `ComboboxOption`, `DateRange`, `DrawerVariant` |
| `shared/components/index.test.ts` | alterar | `requiredProps` dos dois componentes novos |
| `frontend/package.json` (e lockfile) | alterar se preciso | `@internationalized/date` na mesma versão maior que o `reka-ui` instalado usa (§6.1) |

O `BaseDrawer` tem hoje um uso (`shared/layout/MainLayout/AppSidebarDrawer.vue`): a variante padrão continua `nav`, idêntica à atual. Os testes atuais do `BaseDrawer` não mudam.

## 5. Contrato consumido

Nenhum endpoint. O `BaseCombobox` não chama a API: quem usa entrega as opções e o estado de carregamento.

## 6. Componentes

### 6.1. Teste descartável antes da spec ser implementada

No scratchpad, com o `reka-ui` do projeto:
1. Montar `DateRangePickerRoot` + `RangeCalendar` com `locale="pt-BR"` e confirmar nomes dos meses e dias em português, início da semana no domingo e navegação por teclado.
2. Confirmar se o valor do `DateRangePicker` exige objetos `CalendarDate` (`@internationalized/date`). Se sim, declarar o pacote no `package.json` (versão maior igual à dependência do `reka-ui` em `node_modules/reka-ui/package.json`) em vez de depender dele de forma transitiva.
3. Montar `ComboboxRoot` com `ignore-filter` e opções trocadas por fora a cada digitação, confirmando `aria-activedescendant` e seleção por Enter.

Anotar o resultado no `CHANGELOG` do `components`.

### 6.2. `BaseDrawer` — variante `panel`

```ts
export type DrawerVariant = 'nav' | 'panel'
export type DrawerWidth = 'sm' | 'md' | 'lg'

defineProps<{
  title: string
  hideTitle?: boolean
  side?: DrawerSide
  /** sm: 256 px; md: 320 px; lg: 460 px (forms); never more than the screen. */
  width?: DrawerWidth
  /** nav: the sidebar menu (today's layout). panel: a form or detail panel (UI-06). */
  variant?: DrawerVariant
  /** panel only: text under the title, linked with aria-describedby. */
  description?: string
  closeLabel?: string
}>()
```

- `variant="nav"` (padrão): exatamente como hoje.
- `variant="panel"`:
  - largura `lg` = `w-115` (460 px) a partir de `sm`; abaixo de 640 px, `w-full` (sem a faixa de 15% do menu);
  - cabeçalho fixo: título (`text-lg font-semibold`) e `description` (`text-sm text-text-muted`) à esquerda, X à direita (`BaseIconButton`, mesmo `closeLabel`), borda inferior `border-divider`;
  - corpo rolável (`flex-1 overflow-y-auto`, `px-6 py-5`) com o slot padrão;
  - slot `footer` opcional, fixo no fim (`border-t border-divider`, `px-6 py-4`, fundo `bg-surface`);
  - `aria-describedby` aponta para a descrição quando há `description`.

### 6.3. `BaseCombobox`

```ts
export interface ComboboxOption {
  value: string
  label: string
  /** Second line in the list ("Carnes · Saldo 45,5 kg"). */
  description?: string
}

defineProps<{
  modelValue: ComboboxOption | null
  options: ComboboxOption[]
  /** What the user typed; the screen searches with it. */
  search: string
  loading?: boolean
  placeholder?: string
  /** Text of the empty list ("Nenhum insumo encontrado."). */
  emptyText?: string
  /** Text before the first search ("Digite ao menos 2 letras."). */
  hint?: string
  invalid?: boolean
  disabled?: boolean
}>()

defineEmits<{
  'update:modelValue': [option: ComboboxOption | null]
  'update:search': [term: string]
}>()
```

- Base: `ComboboxRoot` do `reka-ui` com `ignore-filter` (a tela filtra pela API), `ComboboxInput`, `ComboboxContent`, `ComboboxItem`.
- Visual: moldura do `BaseInput` (38 px, raio 8 px), lupa (`Search`, `@lucide/vue`) à esquerda; com seleção, mostra o `label` e um botão X ("Limpar seleção") à direita que emite `null`.
- Lista: até a altura de 6 itens com rolagem; item com `label` e `description` (`text-xs text-text-muted`); item ativo com `bg-surface-muted`; carregando: `BaseSpinner` e "Buscando..."; sem resultados: `emptyText`; termo vazio: `hint`.
- Acessibilidade: o `reka-ui` entrega `role="combobox"`, `aria-expanded`, `aria-controls` e `aria-activedescendant`; o rótulo vem do `BaseField` (`id` repassado), como nos outros campos.

### 6.4. `BaseDateRangePicker`

```ts
/** Calendar dates as "YYYY-MM-DD" (no time, no zone): the screen turns them into instants. */
export interface DateRange {
  start: string | null
  end: string | null
}

defineProps<{
  modelValue: DateRange
  /** Last selectable day ("YYYY-MM-DD"); usually today. */
  max?: string
  placeholder?: string
  invalid?: boolean
  disabled?: boolean
}>()

defineEmits<{ 'update:modelValue': [range: DateRange] }>()
```

- Base: `DateRangePickerRoot`, `DateRangePickerTrigger`, `DateRangePickerContent` e `RangeCalendar` do `reka-ui`, `locale="pt-BR"`, semana começando no domingo.
- Gatilho: botão com a moldura do `BaseSelect`, ícone `CalendarDays` e o texto "01/10/2026 – 13/10/2026"; sem período, `placeholder` (padrão "Selecione o período").
- Calendário: um mês por vez, cabeçalho "outubro de 2026" com setas "Mês anterior" / "Próximo mês"; dias fora de `max` desabilitados; início e fim em `bg-primary text-white` (como o `BaseButton` primário), dias entre eles em `bg-primary-soft`; hoje com anel `ring-border-strong`.
- Ao escolher o segundo dia, emite o período e fecha. Escolher um fim antes do início troca os dois (comportamento do `RangeCalendar`).
- Os objetos `CalendarDate` ficam dentro do componente: entrada e saída são sempre strings `YYYY-MM-DD`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Variante `panel` no `BaseDrawer` em vez de um componente novo | Reaproveita foco, Esc, clique fora e animação já testados (UI-03) |
| D2 | `BaseCombobox` sem chamar a API | `shared/` não conhece features nem endpoints (`frontend-architecture` §3) |
| D3 | `DateRange` como strings `YYYY-MM-DD` | A tela não precisa conhecer `@internationalized/date`; o fuso é aplicado pela tela (decisão 26) |
| D4 | Ponto verde do campo de insumo fica fora | O Figma não diz o que ele significa |

## 8. Ajustes em outras specs

- UI-03: "Revisão N (data) — UI-06: `BaseDrawer` ganha `variant` (`nav` padrão, `panel`), largura `lg`, `description` e slot `footer`."

## 9. Critérios de aceite

- [x] Teste descartável da §6.1 feito e anotado; `@internationalized/date` declarado só se necessário.
- [x] `BaseDrawer` `nav` sem mudança visual nem de comportamento (testes atuais verdes).
- [ ] Os três componentes navegáveis só pelo teclado (Tab, setas, Enter, Esc) conferido nas stories. **Não conferido nas stories** (painel do navegador oculto na verificação final); coberto em parte pelos testes de componente (setas e Enter no combobox, Esc no drawer). Axe das stories: sem violações (2026-10-13).
- [x] `vue-tsc --noEmit` e `npm run lint` verdes. Axe das stories novas: **na verificação final da série.**
- [x] Casos da §10 passando.

## 10. Casos de teste

**`BaseDrawer.test.ts`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | `variant="panel"` com `description` e slot `footer` | Título, descrição ligada por `aria-describedby`, X depois do título no DOM, rodapé renderizado fora da área rolável |
| 02 | `variant="panel"` sem `footer` | Sem o contêiner do rodapé |
| 03 | `width="lg"` | Classe `sm:w-115` e `w-full` |

**`BaseCombobox.test.ts`**

| # | Caso | Esperado |
|---|------|----------|
| 04 | Digitar "fil" | Emite `update:search` com "fil" |
| 05 | Opções entregues, seta para baixo e Enter | Emite `update:modelValue` com a opção ativa |
| 06 | `loading` | "Buscando..." visível |
| 07 | Lista vazia com termo | `emptyText` visível |
| 08 | Com seleção, clicar no X | Emite `null`; foco volta ao campo |
| 09 | `invalid` e `disabled` | `aria-invalid="true"`; campo desabilitado |
| 10 | `description` das opções | Segunda linha renderizada |

**`BaseDateRangePicker.test.ts`**

| # | Caso | Esperado |
|---|------|----------|
| 11 | `modelValue` vazio | Gatilho com "Selecione o período" |
| 12 | `modelValue` `{ start: "2026-10-01", end: "2026-10-13" }` | Gatilho com "01/10/2026 – 13/10/2026" |
| 13 | Abrir e clicar em dois dias | Emite `{ start, end }` em `YYYY-MM-DD` e fecha |
| 14 | `max="2026-10-13"` | Dia 14 desabilitado |
| 15 | Calendário aberto | Mês em português ("outubro de 2026"); primeira coluna "dom" |

**`index.test.ts`**

| # | Caso | Esperado |
|---|------|----------|
| 16 | Barril | `BaseCombobox` e `BaseDateRangePicker` exportados e montam com as `requiredProps` |
