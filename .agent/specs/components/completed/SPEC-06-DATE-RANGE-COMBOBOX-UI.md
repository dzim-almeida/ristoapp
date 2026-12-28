# Spec UI-06 — Período com calendário, busca com sugestões e painel lateral de formulário (Light)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-13) |
| Camada       | Frontend (Vue 3 + TypeScript + Tailwind 4) |
| Dependências | UI-01 (`BaseInput`, `BaseField`, tokens), UI-02 (`reka-ui`), UI-03 (`BaseDrawer`), UI-05 |
| Bloqueia     | Transactions 05, Transactions 06 |
| Referência   | [acordo do `transactions`](../../../docs/transactions/ACORDO.md) decisões 30, 31, 34 e 37; Figma `Movimentações (Light)` (`317-1186`), `Entrada de Estoque` (`317-585`) e `Saída de Estoque` (`317-2`) ([`LINKS.md`](../../../docs/transactions/figma/LINKS.md)) |

**Revisões:**

- **Rev. 1 (2026-10-13, implementação):**
  - **Moldura:** `BaseCombobox` e o gatilho do `BaseDateRangePicker` usam a do `BaseInput` e do `BaseSelect` (44 px, `rounded-xl`), não "38 px, raio 8 px" da §6.3 (que não bate com o `BaseInput` atual).
  - Os dias da semana pedem `weekday-format="short"` (o padrão da Reka é `narrow`); o ponto do pt-BR ("dom.") sai na exibição.
  - O texto do campo do combobox é da Reka (`display-value`): o componente não recebe o texto pelo `model-value` do campo, só ouve o que é digitado; digitar sobre uma escolha a desfaz.
  - As duas raízes da Reka não têm elemento: os componentes ficam dentro de um `<div>` (classes de posição chegam nele, como no `BaseSelect`).
  - Teclado e axe nas stories ficam para a verificação final da série (decisão do usuário, 2026-10-13).
- **Rev. 2 (2026-10-13, Transactions 05):** `BaseDateRangePicker` ganhou `label` (nome acessível fora de um `BaseField`). A Reka escreve o próprio `aria-label` no gatilho (o período formatado), então o nome vai por `aria-labelledby` (rótulo + período). Os dois componentes voltaram ao estilo do projeto (aspas simples, sem ponto e vírgula; um `prettier` padrão os tinha reformatado).
- **Rev. 3 (2026-10-13, verificação final da série transactions):** o calendário passa `calendar-label="Calendário do período"` (sem ele, a Reka o nomeava em inglês, "Event Date, outubro de 2026"). Teste em `BaseDateRangePicker.test.ts`.
- **Rev. 4 (2026-10-14, Transactions 09):** `BaseDrawer` ganhou `width="xl"` (500 px; `w-125`/`sm:w-125`) para o alternador de preço por fardo caber no modal "Nova Movimentação" (decisão do usuário). O painel de detalhes continua com `lg` (460 px).
- **Rev. 5 (2026-10-14, UI-07):** o `BaseDrawer` `panel` abre com o foco no próprio painel (`tabindex="-1"`): a dica "Fechar" não abre sozinha; aparece ao passar o mouse e no foco pelo Tab.
- **Rev. 6 (2026-11-20, Sales 13; `shared` aprovada pelo usuário):** o `BaseCombobox` ganhou, sem mudar o uso atual: `group` e `disabled` na opção (cabeçalho por grupo de opções seguidas, com `ComboboxGroup`/`ComboboxLabel`; a desabilitada fica visível, com `aria-disabled`, e não é escolhida); o espaço `option` (conteúdo da opção; padrão segue nome e descrição); o espaço `status` (substitui a lista: erro com "Tentar novamente"); e a prop `searchOnly` (busca e ação: nada fica escolhido no campo, a lista abre ao clicar sem texto, o campo mostra o termo da tela e o X, "Limpar busca", limpa só o termo). Testes e story `SearchOnlyGrouped`.
- **Rev. 7 (2026-11-20, verificação final da série `sales`):** quando as opções mudam com a lista aberta, o `BaseCombobox` destaca de novo a primeira (`highlightFirstItem` da Reka; ela só destaca sozinha com a lista vazia: um termo que trocava as opções deixava o destaque numa opção removida e o Enter não fazia nada, busca do registro manual, Sales 13). Teste em `BaseCombobox.test.ts`.

---

## 1. Objetivo

Três peças que a página de Movimentações e o modal de lançamento precisam:

- **`BaseDateRangePicker`**: período "Personalizado" com calendário em português, início e fim (decisão 31).
- **`BaseCombobox`**: campo de busca com sugestões carregadas pela tela (busca do insumo, decisão 34).
- **`BaseDrawer` com variante `panel`**: painel lateral largo com subtítulo, corpo rolável e rodapé fixo (modal "Nova Movimentação" e "Detalhes do lançamento", decisões 30 e 34).

## 2. Escopo

**Dentro:** os dois componentes novos e a variante `panel` do `BaseDrawer`, com testes e stories; `@internationalized/date` declarado no `package.json` se o teste descartável da §6.1 mostrar que o código precisa importá-lo (instalação autorizada pela decisão 37).

**Fora:** uso nas telas (Transactions 05 e 06); atalhos de período ("Hoje", "Últimos 7 dias"), que ficam no `BaseSelect` da tela (Transactions 05).

## 3. Inventário do Figma

- `Entrada de Estoque` / `Saída de Estoque` (`317-585`, `317-2`): painel à direita com 460 px (x 820 → 1280), título "Nova Movimentação", subtítulo de duas linhas, X no canto superior direito, corpo rolável, botões no rodapé ("Confirmar Movimentação" / "Cancelar Operação"). Sobra: barra de rolagem horizontal do mock.
- Campo "Insumo / Mercadoria": lupa à esquerda, texto "Filé Mignon Grill (Peça Limpa) - PROD-0012", ponto verde à direita (sem significado definido; não entra).
- `Movimentações (Light)` (`317-1186`): não desenha calendário ("Filtros Avançados"); o calendário é desenhado pelo agente (decisão 8 do `inventory`), no estilo do `BaseSelect`.

## 4. Estrutura de arquivos

| Arquivo | Ação | O quê |
|---------|------|-------|
| `shared/components/BaseDrawer/BaseDrawer.vue` | alterar | Prop `variant`, largura `lg`, prop `description`, slot `footer` (§6.2) |
| `shared/components/BaseDrawer/BaseDrawer.test.ts`, `BaseDrawer.stories.ts` | alterar | Casos e story da variante `panel` |
| `shared/components/BaseCombobox/BaseCombobox.vue`, `.test.ts`, `.stories.ts` | criar | §6.3 |
| `shared/components/BaseDateRangePicker/BaseDateRangePicker.vue`, `.test.ts`, `.stories.ts` | criar | §6.4 |
| `shared/components/index.ts` | alterar | Exporta os dois componentes e os tipos `ComboboxOption`, `DateRange`, `DrawerVariant` |
| `shared/components/index.test.ts` | alterar | `requiredProps` dos dois componentes novos |
| `frontend/package.json` (e lockfile) | alterar se preciso | `@internationalized/date` na mesma versão maior que o `reka-ui` instalado usa (§6.1) |

O `BaseDrawer` tem hoje um uso (`shared/layout/MainLayout/AppSidebarDrawer.vue`): a variante padrão continua `nav`, idêntica à atual; os testes atuais não mudam.

## 5. Contrato consumido

Nenhum endpoint. O `BaseCombobox` não chama a API: quem usa entrega as opções e o estado de carregamento.

## 6. Componentes

### 6.1. Teste descartável antes da implementação

No scratchpad, com o `reka-ui` do projeto: (1) montar `DateRangePickerRoot` + `RangeCalendar` com `locale="pt-BR"` e confirmar meses e dias em português, semana começando no domingo e navegação por teclado; (2) confirmar se o valor do `DateRangePicker` exige objetos `CalendarDate` (`@internationalized/date`); se sim, declarar o pacote no `package.json` (versão maior igual à de `node_modules/reka-ui/package.json`) em vez de dependência transitiva; (3) montar `ComboboxRoot` com `ignore-filter` e opções trocadas por fora a cada digitação, confirmando `aria-activedescendant` e seleção por Enter. Anotar o resultado no `CHANGELOG` do `components`.

### 6.2. `BaseDrawer` — variante `panel`

Tipos: `DrawerVariant = 'nav' | 'panel'`; `DrawerWidth = 'sm' | 'md' | 'lg'` (`xl` na Rev. 4). Props: `title`; `hideTitle`; `side`; `width` (`sm` 256 px, `md` 320 px, `lg` 460 px para formulários; nunca mais que a tela); `variant` (`nav` o menu da sidebar, `panel` formulário ou detalhe); `description` (só `panel`, abaixo do título, por `aria-describedby`); `closeLabel`.

- `variant="nav"` (padrão): exatamente como hoje.
- `variant="panel"`: largura `lg` = `w-115` (460 px) a partir de `sm`, abaixo de 640 px `w-full` (sem a faixa de 15% do menu); cabeçalho fixo com título (`text-lg font-semibold`) e `description` (`text-sm text-text-muted`) à esquerda, X à direita (`BaseIconButton`, mesmo `closeLabel`), borda inferior `border-divider`; corpo rolável (`flex-1 overflow-y-auto`, `px-6 py-5`) com o slot padrão; slot `footer` opcional, fixo no fim (`border-t border-divider`, `px-6 py-4`, `bg-surface`); `aria-describedby` aponta para a descrição quando há `description`.

### 6.3. `BaseCombobox`

`ComboboxOption`: `value: string`; `label: string`; `description?: string` (segunda linha: "Carnes · Saldo 45,5 kg"); `group`, `disabled` (Rev. 6). Props: `modelValue: ComboboxOption | null`; `options`; `search: string` (o que o usuário digitou; a tela busca com ele); `loading`; `placeholder`; `emptyText` ("Nenhum insumo encontrado."); `hint` (antes da primeira busca, "Digite ao menos 2 letras."); `invalid`; `disabled`; `searchOnly` (Rev. 6). Eventos: `update:modelValue` (`ComboboxOption | null`); `update:search` (`string`).

- Base: `ComboboxRoot` do `reka-ui` com `ignore-filter` (a tela filtra pela API), `ComboboxInput`, `ComboboxContent`, `ComboboxItem`.
- Visual: moldura do `BaseInput` (44 px, Rev. 1), lupa (`Search`) à esquerda; com seleção, mostra o `label` e um X ("Limpar seleção") à direita que emite `null`.
- Lista: até a altura de 6 itens com rolagem; item com `label` e `description` (`text-xs text-text-muted`); ativo com `bg-surface-muted`; carregando: `BaseSpinner` e "Buscando..."; sem resultados: `emptyText`; termo vazio: `hint`.
- A11y: a Reka entrega `role="combobox"`, `aria-expanded`, `aria-controls` e `aria-activedescendant`; o rótulo vem do `BaseField` (`id` repassado).

### 6.4. `BaseDateRangePicker`

`DateRange`: `{ start: string | null; end: string | null }`, datas de calendário como `"YYYY-MM-DD"` (sem hora nem fuso; a tela as converte em instantes). Props: `modelValue: DateRange`; `max` (último dia selecionável, em geral hoje); `placeholder` (padrão "Selecione o período"); `label` (Rev. 2); `invalid`; `disabled`. Evento `update:modelValue` (`DateRange`).

- Base: `DateRangePickerRoot`, `DateRangePickerTrigger`, `DateRangePickerContent` e `RangeCalendar`, `locale="pt-BR"`, semana começando no domingo.
- Gatilho: botão com a moldura do `BaseSelect`, ícone `CalendarDays` e "01/10/2026 – 13/10/2026"; sem período, `placeholder`.
- Calendário: um mês por vez, cabeçalho "outubro de 2026" com setas "Mês anterior"/"Próximo mês"; dias fora de `max` desabilitados; início e fim em `bg-primary text-white`, dias entre eles em `bg-primary-soft`; hoje com anel `ring-border-strong`.
- Ao escolher o segundo dia, emite o período e fecha; um fim antes do início troca os dois (comportamento do `RangeCalendar`). Os `CalendarDate` ficam dentro do componente: entrada e saída são strings `YYYY-MM-DD`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Variante `panel` no `BaseDrawer`, não um componente novo | Reaproveita foco, Esc, clique fora e animação já testados (UI-03) |
| D2 | `BaseCombobox` sem chamar a API | `shared/` não conhece features nem endpoints (`frontend-architecture` §3) |
| D3 | `DateRange` como strings `YYYY-MM-DD` | A tela não precisa conhecer `@internationalized/date`; o fuso é da tela (decisão 26) |
| D4 | Ponto verde do campo de insumo fica fora | O Figma não diz o que ele significa |

## 8. Ajustes em outras specs

UI-03: "Revisão N (data) — UI-06: `BaseDrawer` ganha `variant` (`nav` padrão, `panel`), largura `lg`, `description` e slot `footer`." (feito: UI-03 Rev. 8).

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
