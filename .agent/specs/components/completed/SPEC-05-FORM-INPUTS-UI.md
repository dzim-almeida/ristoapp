# Spec UI-05 — Campos de formulário numéricos, área de texto e indicador clicável (Light)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-08) |
| Camada       | Frontend (Vue 3 + TypeScript + Tailwind 4) |
| Dependências | UI-01 (`BaseInput`, `BaseField`, tokens), UI-02 (`reka-ui` e convenções), UI-04 (`BaseStatCard`, `BaseOptionCardGroup` como referência de grupo de rádio) |
| Bloqueia     | Inventory 05, Inventory 06, Inventory 07 |
| Referência   | [acordo do `inventory`](../../../docs/inventory/ACORDO.md) decisões 10, 18, 21, 23, 24, 26; Figma "Cadastro de Insumo (Light)" (`277-1352`) e "Visão Geral de Estoque (Light)" (`259-2`) ([`LINKS.md`](../../../docs/inventory/figma/LINKS.md)); regra `api-contract` (decimais como string, Inventory 02 §6.12) |

> **Revisão 1 (2026-10-07) — zeros à direita (Inventory 05 §12, aprovada pelo usuário):** o `formatDecimal` remove os zeros à direita **além do `minPlaces`** também com opções, como já faz sem elas: `formatDecimal("45.8300", { minPlaces: 2, maxPlaces: 4 })` → "45,83"; `("0.0108", { minPlaces: 2, maxPlaces: 4 })` → "0,0108"; `("10.0000", { minPlaces: 2, maxPlaces: 4 })` → "10,00". O caso 27 ganha esses três exemplos.

> **Revisão 2 (2026-10-07) — `compareDecimal` (Inventory 07 §12, aprovada pelo usuário):** o `shared/utils/decimal.ts` ganha `export function compareDecimal(a: string, b: string): -1 | 0 | 1`, exato e sem `Number` (mesma validação de entrada das outras funções: ponto fixo, senão `Error`). Serve ao formulário de insumo para validar mínimo < máximo e os limites. Casos novos: `("10", "9.999")` → `1`; `("0.5", "0.50")` → `0`; `("-1", "0")` → `-1`; `("1,5", "1")` lança `Error`.

> **Revisão 3 (2026-10-08) — implementação:** (1) **`BaseInput` ganha a prop `align: 'start' | 'end'`** (padrão `start`, nada muda nos usos atuais): o `class` do `BaseInput` vai para o wrapper, e o caso 16 pede `text-right` no próprio `<input>`. O `BaseDecimalInput` passa `align="end"` com `alignEnd`. (2) **Contraste (axe):** o sufixo do `BaseDecimalInput` desabilitado e o rótulo do `BaseStatCard` pressionado usam `text-text-body`, porque `text-text-muted` fica abaixo de 4,5:1 sobre o fundo desabilitado e sobre o `primary-soft` (mesma solução do `BaseOptionCard` selecionado, UI-04). (3) **Figma (MCP, `277:2752` e `277:2683`):** o frame do cadastro desenha campos brancos de 38 px com raio 8 px e sufixo `#9CA3AF` com 12 px de folga. A moldura segue o `BaseInput` (R1 desta spec, UI-01), e o sufixo segue o §6.2 (`text-text-muted`, `pr-3.5`), porque `#9CA3AF` sobre branco tem contraste de cerca de 2,5:1. (4) O `BaseDecimalInput` entrega o componente à biblioteca por *function ref* (`bindInput`), porque o `vue-tsc` acusava o `inputRef` como não lido com `ref="inputRef"`.

> **Revisão 4 (2026-10-08) — espaçamento do `BaseSegmentedControl` (decisão do usuário, Inventory 07 Revisão 4):** as opções passam de `px-3` para `px-5` (20 px de cada lado). O único uso é a forma do custo inicial no cadastro de insumo. (A seleção em vermelho-claro, `primary-soft`, foi testada e revertida pelo usuário: a selecionada continua branca.)

> **Revisão 5 (2026-10-08) — `BaseSegmentedControl` desabilitado (Inventory 07 Revisão 4):** prop `disabled` (padrão `false`), repassada ao `RadioGroupRoot`: todas as opções bloqueadas, a escolha mantida, `opacity-60` e `cursor-not-allowed`. Teste em `BaseSegmentedControl.test.ts`.

> **Revisão 6 (2026-10-08) — `BaseStatCard` com altura uniforme e sufixo (decisão do usuário, Inventory 08 Revisão 3):** (1) as duas raízes ganham `h-full`: os cards de uma linha ficam com a mesma altura, qualquer que seja o conteúdo (vale para a Visão Geral, a Equipe e o detalhe do insumo). (2) Prop `suffix` (opcional): texto menor (`text-sm`, `text-text-muted`) ao lado do valor, separado por um espaço real, para o leitor de tela ler "R$ 10,75 / kg"; a unidade deixa de fazer o valor quebrar em duas linhas. Testes em `BaseStatCard.test.ts`.

> **Revisão 7 (2026-10-08) — valor inicial do `BaseDecimalInput` (bug, Inventory 08 Revisão 5):** com o formulário preenchido durante a montagem (`form.reset` do item salvo), o campo abria vazio: o `setValue` da biblioteca não age antes de ela segurar o `<input>`, e o gancho `mounted` do `v-model` do `BaseInput` reescrevia o texto vazio do primeiro render. O valor de fora passa a ser aplicado em `flush: 'post'` também quando a biblioteca recebe o input, e o `<input>` é alinhado com o `formattedValue` depois de um `nextTick` (nunca com foco). Testes em `BaseDecimalInput.test.ts` e no caso novo de `ItemDetailView.test.ts`; aprendizado em `docs/components/learn/`.

> **Revisão 8 (2026-10-08) — `BaseStatCard` só indicador (decisão do usuário, Inventory 05 Revisão 3):** o modo botão (`interactive`, `pressed`, evento `click`, §6.4) sai junto com o card "Abaixo do mínimo" clicável, seu único uso; os casos 23 a 25 e as três stories `Interactive*` saem. O card é sempre a lista de descrição (caso 22).

> **Revisão 9 (2026-10-13) — Transactions 06:** `shared/utils/decimal.ts` ganha `addDecimal(a, b, places)` (soma exata por inteiros escalados; subtrair = somar o negativo).

> **Revisão 10 (2026-10-14) — UI-07:** `BaseStatCard` com a tipografia do Figma de Movimentações (rótulo de 11 px em caixa alta, valor de 20 px, ícone suave de 32 px no topo, sem sombra), em todas as telas que o usam; `BaseSegmentedControl` corta texto longo com reticências e mostra o texto inteiro no `title`.

---

## 1. Objetivo

Criar os primitivos que as telas do estoque precisam e que ainda não existem, de forma genérica:

| Peça | Onde aparece |
|------|--------------|
| `BaseTextarea` | "Descrição (opcional)" no cadastro de insumo |
| `BaseDecimalInput` | Custo inicial ("R$"), estoque inicial, mínimo e máximo ("KG"), fator da embalagem ("contém 1,2 kg") |
| `BaseSegmentedControl` | Alternador "Valor total" / "Preço por kg" do custo inicial (não desenhado, decisão 23) |
| `BaseStatCard` clicável | Card "Abaixo do mínimo", que filtra a lista (decisão 21) |
| `shared/utils/decimal.ts` | Formatação pt-BR de decimais e dinheiro a partir de string, e a conta exata da prévia "= 1.200 g no estoque" (decisão 24) |

## 2. Escopo

**Dentro do escopo**
- Os três componentes novos, a variante clicável do `BaseStatCard` e o `decimal.ts`.
- Stories, testes unitários e axe, como nas UI-01 a UI-04.

**Fora do escopo**
- Qualquer texto, unidade ou regra do estoque. Os componentes não sabem o que é "kg": quem usa passa o sufixo.
- Limite máximo aplicado durante a digitação (§6.2, D3): a validação do formulário (zod) e a API cuidam disso.
- Números negativos: nenhum campo do estoque aceita.
- Tema escuro.

---

## 3. Inventário do Figma

| Elemento | Frame | Detalhe visível |
|----------|-------|-----------------|
| Área de texto | `277-1352` | Mesma borda, fundo e raio do `BaseInput`; cerca de 80 px de altura; placeholder "Detalhes adicionais, marca preferencial ou especificações técnicas..." |
| Campo com sufixo | `277-1352` | "0,00" à esquerda e "R$" ou "KG" em caixa-alta, cinza, à direita, dentro do campo |
| Fator da embalagem | `277-1352` | Campo numérico curto ("1,2", alinhado à direita) ao lado de um select de unidade ("kg") |
| Cards | `259-2` | Os cards não são clicáveis no Figma; a variante é decisão do acordo (21) |

**Medidas finas** (alturas, cor do sufixo, alinhamento) são lidas pelo Figma MCP na implementação (skill `design` §1.1), como na UI-04. Esta spec fixa o comportamento e o contrato.

---

## 4. Recomendações

| # | Recomendação | Motivo |
|---|--------------|--------|
| R1 | `BaseDecimalInput` sobre o `vue-currency-input` (3.2.2, já no `package.json` e sem uso), montado **em volta do `BaseInput`** | Máscara pt-BR testada (milhar, vírgula, casas) e o visual, o `BaseField` e o slot de sufixo do `BaseInput` de graça. Nenhuma dependência nova |
| R2 | O valor do `v-model` é **string decimal em ponto fixo** (`"1.500"`), nunca `number` | Regra `api-contract` (decimais como string); o formulário envia o que recebe |
| R3 | `BaseSegmentedControl` sobre o `RadioGroup` da Reka | Escolha única sempre preenchida, setas e papéis ARIA corretos, como o `BaseOptionCardGroup` |
| R4 | Formatação de decimais por manipulação de string, sem `Number` | Valores com até 19 dígitos (quantidades na base) passam da precisão do `float` |

---

## 5. Dependências novas

Nenhuma. `vue-currency-input` 3.2.2, `reka-ui` e `@lucide/vue` já estão instalados.

---

## 6. Especificação técnica

### 6.1. `BaseTextarea`

```ts
defineOptions({ inheritAttrs: false })

const props = withDefaults(defineProps<{
  /** Visible lines; the user can still resize vertically. */
  rows?: number
  /** Shows "N/max" under the field; needs the native maxlength. */
  counter?: boolean
  invalid?: boolean
  disabled?: boolean
  readonly?: boolean
}>(), { rows: 3, counter: false, invalid: false, disabled: false, readonly: false })

const model = defineModel<string>()
```

- Mesmo padrão do `BaseInput`:
  - atributos nativos (`maxlength`, `placeholder`, `name`) vão para o `<textarea>`;
  - `class` e `style` ficam na raiz;
  - lê o `FIELD_CONTEXT` (id, `aria-describedby`, inválido, obrigatório).
- **Visual:** as mesmas classes de borda, fundo, raio, foco e erro do `BaseInput`, com `py-3`, `resize-y` e `min-h-20`.
- **Contador:** com `counter` e `maxlength`, mostra `{{ length }}/{{ maxlength }}` em `text-xs text-text-muted`, alinhado à direita, abaixo do campo. Ele não é anunciado a cada tecla (sem `aria-live`). O leitor de tela já recebe o limite pelo `maxlength`.
- **Raiz:** um único elemento, um `div` com o campo e o contador (`index.test.ts`).

### 6.2. `BaseDecimalInput`

```ts
const props = withDefaults(defineProps<{
  /** Maximum decimal places the user can type. */
  places?: number
  /** Always shows every place ("129,00"), as money. Otherwise "1,5" stays "1,5". */
  fixed?: boolean
  /** Text at the right inside the field ("R$", "KG"). Decorative: the label says the unit. */
  suffix?: string
  /** Text aligned to the right (short fields, as the package factor). */
  alignEnd?: boolean
  invalid?: boolean
  disabled?: boolean
  readonly?: boolean
}>(), { places: 2, fixed: false, alignEnd: false, invalid: false, disabled: false, readonly: false })

/** Fixed-point decimal text ("1.500", "129.00"), or null when empty. */
const model = defineModel<string | null>({ default: null })
```

**Montagem.** O componente renderiza um `BaseInput` com `ref` e entrega esse `ref` ao `useCurrencyInput(options, false)`. Opções:

```ts
{
  currency: 'BRL',                        // required by the library; never shown
  currencyDisplay: CurrencyDisplay.hidden,
  locale: 'pt-BR',
  precision: props.fixed ? props.places : { min: 0, max: props.places },
  valueRange: { min: 0 },
  hideGroupingSeparatorOnFocus: false,
}
```

| Regra | Detalhe |
|-------|---------|
| Saída | `watch(numberValue)`: `null` → `model = null`; número → `model = n.toFixed(places)`. Assim `1.5` vira `"1.500"` com `places = 3` e `129.5` vira `"129.50"` com `places = 2` |
| Entrada de fora | `watch(model)`: se `model` difere do que o campo representa, `setValue(model === null ? null : Number(model))`. O `Number` aqui só posiciona o valor no campo (até 15 dígitos significativos, folgado para os limites da Inventory 02 §4.2), sem conta |
| `v-model` do `BaseInput` | Recebe `formattedValue ?? ''` e ignora os eventos dele. Sem isso, o `v-model` nativo do `BaseInput` apagaria o texto quando o componente re-renderiza sem foco (por exemplo, ao ganhar o estado de erro). Ver caso 12 |
| Atributos | `inputmode="decimal"`, `autocomplete="off"`, `type="text"`; os demais atributos chegam ao `<input>` pelo `BaseInput` |
| Sufixo | No slot `trailing` do `BaseInput` (`trailingSpace: 'icon'`), um `<span aria-hidden="true">` em `text-xs font-semibold uppercase text-text-muted` com `pr-3.5`. É decorativo: o rótulo do campo já diz a unidade ("ESTOQUE MÍNIMO (KG)") |
| `alignEnd` | `text-right` no `<input>` |

**Comportamento conferido** com teste descartável (vue-currency-input 3.2.2, jsdom, 2026-10-07):

| Digitado | `places` | Valor | No campo |
|----------|----------|-------|----------|
| "1234,567" | 3 | `1234.567` | "1.234,567" |
| "1,2345" | 3 | `1.234` | "1,234" (casa extra cortada) |
| "1.234" | 3 | `1234` | "1.234" (ponto é milhar em pt-BR) |
| "abc" | 3 | `null` | "" |
| "129,5" | 2, `fixed` | `129.5` | "129,50" |
| `setValue(45.5)` | 3 | `45.5` | "45,5" |

Mais três achados do mesmo teste:
- A biblioteca encontra o `<input>` dentro do `BaseInput` quando recebe o componente pelo `ref`.
- O `valueRange.max` **não** é aplicado durante a digitação ("9999999" passa). O limite máximo fica com o zod e a API (D3).
- Num teste, digitar logo depois de montar, sem foco nem `flushPromises`, devolve `null`. Os testes focam o campo antes de digitar.

### 6.3. `BaseSegmentedControl`

```ts
export interface SegmentedOption {
  value: string
  label: string
}

defineProps<{
  options: SegmentedOption[]
  /** Accessible name of the group (or aria-labelledby). */
  legend?: string
  /** Stretches to the container width, options with equal width. */
  block?: boolean
}>()

const model = defineModel<string>({ required: true })
```

- **Estrutura:** `RadioGroupRoot` com `orientation="horizontal"` e um `RadioGroupItem` por opção, cada um com o texto visível. Sempre há uma opção marcada, e não há "desmarcar".
- **Visual:** trilho `inline-flex rounded-xl bg-surface-muted p-1` com borda `border-border`. Opção `h-9 rounded-lg px-3 text-sm font-medium text-text-body`; a marcada ganha `bg-surface text-text shadow-field`. Foco em `ring-4 ring-focus-ring` no item focado (learn `reka-roving-focus-no-focus-visible-style`).
- **Com `block`:** `flex w-full` e itens `flex-1`.
- **Sem opção desabilitada:** nenhum caso de uso agora (YAGNI). Os aprendizados da Reka sobre item desabilitado e setas no jsdom continuam valendo para os testes.
- Fica fora do `BaseField`: o grupo tem nome próprio (`legend`). Quem usa pode pôr um rótulo visível e ligá-lo por `aria-labelledby`.

### 6.4. `BaseStatCard` clicável

Duas props novas, sem mudar o uso atual:

```ts
/** Renders the card as a toggle button (aria-pressed) and emits click. */
interactive?: boolean
/** Pressed state of the toggle; only with interactive. */
pressed?: boolean
```

- **Sem `interactive`:** idêntico ao de hoje (`div` com `dl`). Os testes atuais continuam valendo.
- **Com `interactive`:** a raiz vira `<button type="button" :aria-pressed="pressed">`, que emite `click`.
  - Dentro de um `button` não cabe `dl` (o conteúdo de botão é só texto e elementos de texto). O rótulo e o valor passam a ser dois `<span>` empilhados, e o nome acessível fica "Abaixo do mínimo 12".
  - **Visual:** o mesmo cartão, mais `hover:border-border-strong`, `focus-visible:ring-4 focus-visible:ring-focus-ring` e `cursor-pointer`.
  - **Pressionado:** `border-primary-soft-border bg-primary-soft ring-1 ring-inset ring-primary-soft-border`, as mesmas classes do `BaseOptionCard` selecionado no tom `brand`.
- **Carregando** (`loading`) com `interactive`: o botão fica `disabled` até o valor chegar.

### 6.5. `shared/utils/decimal.ts`

Funções puras sobre strings em ponto fixo (o formato da API), sem `Number`:

```ts
/** "1234.5" -> "1.234,5"; places pads or rounds half up. null -> "—". */
export function formatDecimal(value: string | null, options?: { minPlaces?: number; maxPlaces?: number }): string

/** "72480.5" -> "R$ 72.480,50" (always 2 places). null -> "—". */
export function formatMoney(value: string | null): string

/** Exact a × b with BigInt, rounded half up to `places`: ("10", "1200.0000", 4) -> "12000.0000". */
export function multiplyDecimal(a: string, b: string, places: number): string
```

| Regra | Detalhe |
|-------|---------|
| Entrada | Ponto fixo, como a API manda (`-?\d+(\.\d+)?`). Outro formato lança `Error('Invalid decimal text: ...')` (bug de quem chama) |
| `formatDecimal` | Sem opções: mostra as casas que vierem, sem zeros à direita ("12.000" → "12"; "1.500" → "1,5"). `minPlaces` completa com zeros e `maxPlaces` arredonda a metade para cima |
| Milhar | Ponto a cada três dígitos da parte inteira ("1234567" → "1.234.567"); sinal preservado |
| `formatMoney` | `R$` + espaço comum + `formatDecimal(value, { minPlaces: 2, maxPlaces: 2 })`. Espaço comum, e não o ` ` do `Intl`, para os testes compararem texto simples; a quebra de linha no meio não acontece porque as células usam `whitespace-nowrap` |
| `multiplyDecimal` | Converte as duas strings para `BigInt` escalado, multiplica e arredonda a metade para cima nas `places` pedidas. Serve à prévia "10 latas × 1.200 g = 12.000 g" e a "1,2 kg = 1.200 g" (fator 1000). É a única conta de decimais no frontend (decisão 24) |

---

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `v-model` do `BaseDecimalInput` em string, com `toFixed(places)` na saída | Formato da API; a conversão `number` → string acontece num só lugar |
| D2 | O `BaseDecimalInput` passa ao `BaseInput` o texto formatado pela biblioteca | Evita o `v-model` nativo apagar o campo num re-render sem foco |
| D3 | Sem limite máximo durante a digitação | A biblioteca não o aplica (conferido); clamp silencioso esconderia o erro, e o formulário mostra a mensagem |
| D4 | Sufixo decorativo (`aria-hidden`) | A unidade está no rótulo; o sufixo lido a cada foco seria repetitivo |
| D5 | `BaseStatCard` interativo como botão de alternar (`aria-pressed`) | O card liga e desliga um filtro: é um estado, não uma navegação |
| D6 | Formatação de decimais por string, não pelo `Intl.NumberFormat` | Precisão (R4); o `Intl` converte para `Number` |

---

## 8. Ajustes em outras specs

Nenhum. As telas do estoque (Inventory 05 a 08) passam a citar estes componentes.

---

## 9. Critérios de aceite

- [x] Os três componentes e o `decimal.ts` existem, são exportados (`index.ts` para os componentes) e seguem o §6.
- [x] O `BaseStatCard` sem `interactive` não muda; com `interactive`, é um botão de alternar acessível.
- [x] O `BaseDecimalInput` entrega strings no formato da API e mostra pt-BR; o texto sobrevive a re-render sem foco.
- [x] Stories de cada estado (vazio, preenchido, erro dentro do `BaseField`, desabilitado; o card normal, interativo, pressionado e carregando) e axe sem violações nelas (learn `axe-in-storybook-iframes`).
- [x] O `index.test.ts` confere o elemento raiz dos componentes novos.
- [x] Digitação, setas do segmentado e o card pressionado conferidos no navegador pelas stories (skill `verify`/`design`), porque o jsdom não move o foco da Reka (learn `reka-radio-arrows-jsdom-and-automation`).
- [x] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` verdes.

## 10. Casos de teste

### 10.1. `BaseTextarea.test.ts`

| # | Cenário | Esperado |
|---|---------|----------|
| 01 | `v-model` | Digitar atualiza o modelo; mudar o modelo atualiza o campo |
| 02 | Dentro de `BaseField` com erro e `required` | `id`, `aria-describedby`, `aria-invalid` e `aria-required` vindos do campo |
| 03 | `maxlength="1000"` e `placeholder` | No `<textarea>`, não na raiz; `class` na raiz |
| 04 | `counter` com 12 caracteres e `maxlength=1000` | Texto "12/1000"; sem `maxlength`, nada |
| 05 | `rows` | Atributo `rows` no `<textarea>` (padrão 3) |
| 06 | `disabled` | `<textarea disabled>` |

### 10.2. `BaseDecimalInput.test.ts`

Cada teste foca o campo antes de digitar (§6.2).

| # | Cenário | Esperado |
|---|---------|----------|
| 07 | `places=3`, digitar "1234,567" | `update:modelValue` com `"1234.567"`; campo "1.234,567" |
| 08 | `places=3`, digitar "1,5" | `"1.500"` |
| 09 | `places=2 fixed`, digitar "129,5" | `"129.50"`; campo "129,50" |
| 10 | Apagar tudo | `null` |
| 11 | `modelValue="45.500"` vindo de fora; depois `null` | Campo "45,5"; depois vazio |
| 12 | Campo preenchido, sem foco, troca `invalid` para `true` (re-render) | O texto continua no campo e nenhum `update:modelValue` é emitido |
| 13 | `suffix="KG"` | Texto "KG" no slot da direita, com `aria-hidden="true"` |
| 14 | Dentro de `BaseField` com erro | `aria-invalid` e `aria-describedby` no `<input>` |
| 15 | Atributos | `inputmode="decimal"`, `autocomplete="off"`, `type="text"`; `name` e `aria-label` repassados |
| 16 | `alignEnd` | `<input>` com `text-right` |
| 17 | Digitar "abc" | Modelo `null` |

### 10.3. `BaseSegmentedControl.test.ts`

| # | Cenário | Esperado |
|---|---------|----------|
| 18 | Duas opções, `modelValue="total"` | `role="radiogroup"` com `aria-label` do `legend`; dois `role="radio"`; o primeiro com `aria-checked="true"` e as classes de marcado |
| 19 | Clique na segunda | `update:modelValue` com o valor dela |
| 20 | `block` | Raiz com `w-full` e itens com `flex-1` |
| 21 | Setas | Conferidas no navegador (jsdom não move o foco da Reka; learn citado); o teste só confere `orientation="horizontal"` |

### 10.4. `BaseStatCard.test.ts` (acréscimos)

| # | Cenário | Esperado |
|---|---------|----------|
| 22 | Sem `interactive` | Igual aos casos 23 e 24 da UI-04 (`div`, `dt`, `dd`) |
| 23 | `interactive` e `pressed=false` | `<button type="button" aria-pressed="false">` com rótulo e valor em `span`; clique emite `click` |
| 24 | `pressed=true` | `aria-pressed="true"` e as classes de pressionado |
| 25 | `interactive` e `loading` | Botão `disabled`, esqueleto no lugar do valor |

### 10.5. `shared/utils/decimal.test.ts`

| # | Cenário | Esperado |
|---|---------|----------|
| 26 | `formatDecimal("1234567.5")`, `("12.000")`, `("0.500")`, `("-1234.5")` | "1.234.567,5", "12", "0,5", "-1.234,5" |
| 27 | `formatDecimal("10.7500", { minPlaces: 2, maxPlaces: 2 })`, `("0.005", { maxPlaces: 2 })`, `("1", { minPlaces: 3 })` | "10,75", "0,01", "1,000" |
| 28 | `formatDecimal(null)`; `formatMoney(null)` | "—" nos dois |
| 29 | `formatMoney("72480.5")`, `("0")`, `("129.00")` | "R$ 72.480,50", "R$ 0,00", "R$ 129,00" |
| 30 | `multiplyDecimal("10", "1200.0000", 4)`, `("1.2", "1000", 0)`, `("2.333", "1200.5", 4)`, `("0.0005", "1", 3)` | "12000.0000", "1200", "2800.7665", "0.001" |
| 31 | Valor com 19 dígitos: `multiplyDecimal("999999.999", "99999999.0000", 4)` | `"99999998900000.0010"`, exato (999.999,999 × 99.999.999 = 99.999.998.900.000,001) |
| 32 | `formatDecimal("1e3")`, `formatDecimal("1,5")` | Lança `Error` |

### 10.6. `index.test.ts`

| # | Cenário | Esperado |
|---|---------|----------|
| 33 | Componentes novos | `BaseTextarea`, `BaseDecimalInput` e `BaseSegmentedControl` passam classes de posicionamento ao elemento raiz |
