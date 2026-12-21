# Spec UI-05 — Campos de formulário numéricos, área de texto e indicador clicável (Light)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-08) |
| Camada       | Frontend (Vue 3 + TypeScript + Tailwind 4) |
| Dependências | UI-01 (`BaseInput`, `BaseField`, tokens), UI-02 (`reka-ui` e convenções), UI-04 (`BaseStatCard`, `BaseOptionCardGroup` como referência de grupo de rádio) |
| Bloqueia     | Inventory 05, Inventory 06, Inventory 07 |
| Referência   | [acordo do `inventory`](../../../docs/inventory/ACORDO.md) decisões 10, 18, 21, 23, 24, 26; Figma "Cadastro de Insumo (Light)" (`277-1352`) e "Visão Geral de Estoque (Light)" (`259-2`) ([`LINKS.md`](../../../docs/inventory/figma/LINKS.md)); regra `api-contract` (decimais como string, Inventory 02 §6.12) |

**Revisões:**

- **Rev. 1 (2026-10-07, zeros à direita, Inventory 05 §12):** `formatDecimal` remove os zeros à direita **além do `minPlaces`** também com opções: `("45.8300", { minPlaces: 2, maxPlaces: 4 })` → "45,83"; `("0.0108", …)` → "0,0108"; `("10.0000", …)` → "10,00". O caso 27 ganha esses três exemplos.
- **Rev. 2 (2026-10-07, `compareDecimal`, Inventory 07 §12):** `shared/utils/decimal.ts` ganha `compareDecimal(a: string, b: string): -1 | 0 | 1`, exato e sem `Number` (mesma validação de entrada; ponto fixo, senão `Error`), para validar mínimo < máximo e os limites. Casos novos: `("10", "9.999")` → `1`; `("0.5", "0.50")` → `0`; `("-1", "0")` → `-1`; `("1,5", "1")` lança `Error`.
- **Rev. 3 (2026-10-08, implementação):**
  - `BaseInput` ganha `align: 'start' | 'end'` (padrão `start`): o `class` do `BaseInput` vai para o wrapper, e o caso 16 pede `text-right` no próprio `<input>`; o `BaseDecimalInput` passa `align="end"` com `alignEnd`.
  - Contraste (axe): o sufixo do `BaseDecimalInput` desabilitado e o rótulo do `BaseStatCard` pressionado usam `text-text-body` (`text-text-muted` fica abaixo de 4,5:1; mesma solução do `BaseOptionCard` selecionado).
  - Figma (MCP, `277:2752` e `277:2683`): campos brancos de 38 px, raio 8 px, sufixo `#9CA3AF` com 12 px de folga. A moldura segue o `BaseInput` (R1) e o sufixo segue o §6.2 (`text-text-muted`, `pr-3.5`), porque `#9CA3AF` sobre branco dá ~2,5:1.
  - O `BaseDecimalInput` entrega o input à biblioteca por *function ref* (`bindInput`), porque o `vue-tsc` acusava o `inputRef` como não lido.
- **Rev. 4 (2026-10-08, Inventory 07 R4):** `BaseSegmentedControl` com opções `px-5` (era `px-3`); único uso: forma do custo inicial. (A seleção em `primary-soft` foi testada e revertida pelo usuário: a selecionada continua branca.)
- **Rev. 5 (2026-10-08, Inventory 07 R4):** `BaseSegmentedControl` ganha `disabled` (padrão `false`), repassada ao `RadioGroupRoot`: todas as opções bloqueadas, a escolha mantida, `opacity-60` e `cursor-not-allowed`. Teste em `BaseSegmentedControl.test.ts`.
- **Rev. 6 (2026-10-08, Inventory 08 R3):** `BaseStatCard` com altura uniforme (as duas raízes ganham `h-full`: cards de uma linha com a mesma altura; vale para Visão Geral, Equipe e detalhe do insumo) e prop `suffix` opcional (`text-sm text-text-muted` ao lado do valor, separado por espaço real, para o leitor ler "R$ 10,75 / kg"; a unidade não quebra o valor em duas linhas). Testes em `BaseStatCard.test.ts`.
- **Rev. 7 (2026-10-08, bug, Inventory 08 R5):** com o formulário preenchido na montagem (`form.reset` do item salvo), o `BaseDecimalInput` abria vazio (o `setValue` da biblioteca não age antes de ela segurar o `<input>`, e o `mounted` do `v-model` do `BaseInput` reescrevia o texto vazio). O valor de fora passa a ser aplicado em `flush: 'post'` também quando a biblioteca recebe o input, e o `<input>` é alinhado com o `formattedValue` depois de um `nextTick` (nunca com foco). Testes em `BaseDecimalInput.test.ts` e `ItemDetailView.test.ts`; aprendizado em `docs/components/learn/`.
- **Rev. 8 (2026-10-08, Inventory 05 R3):** o modo botão do `BaseStatCard` (`interactive`, `pressed`, evento `click`, §6.4) **sai** junto com o card "Abaixo do mínimo" clicável, seu único uso; os casos 23 a 25 e as três stories `Interactive*` saem. O card é sempre a lista de descrição (caso 22).
- **Rev. 9 (2026-10-13, Transactions 06):** `decimal.ts` ganha `addDecimal(a, b, places)` (soma exata por inteiros escalados; subtrair = somar o negativo).
- **Rev. 10 (2026-10-14, UI-07):** `BaseStatCard` com a tipografia do Figma de Movimentações (rótulo 11 px em caixa alta, valor 20 px, ícone suave de 32 px no topo, sem sombra), em todas as telas que o usam; `BaseSegmentedControl` corta texto longo com reticências e mostra o texto inteiro no `title`.

---

## 1. Objetivo

Criar primitivos genéricos que as telas do estoque precisam: `BaseTextarea` ("Descrição (opcional)"), `BaseDecimalInput` (custo inicial "R$", estoque inicial, mínimo e máximo "KG", fator do fardo), `BaseSegmentedControl` (alternador "Valor total" / "Preço por kg", decisão 23), `BaseStatCard` clicável (card "Abaixo do mínimo" que filtra a lista, decisão 21; **removido na Rev. 8**) e `shared/utils/decimal.ts` (formatação pt-BR de decimais e dinheiro a partir de string e a conta exata da prévia "= 1.200 g no estoque", decisão 24).

## 2. Escopo

**Dentro:** os três componentes, a variante clicável do `BaseStatCard` e o `decimal.ts`; stories, testes e axe.

**Fora:** texto, unidade ou regra do estoque (quem usa passa o sufixo); limite máximo durante a digitação (§6.2, D3; zod e API cuidam); números negativos (nenhum campo do estoque aceita); tema escuro.

---

## 3. Inventário do Figma

- **Área de texto** (`277-1352`): borda, fundo e raio do `BaseInput`; ~80 px de altura; placeholder "Detalhes adicionais, marca preferencial ou especificações técnicas...".
- **Campo com sufixo** (`277-1352`): "0,00" à esquerda e "R$"/"KG" em caixa-alta, cinza, à direita, dentro do campo. **Fator do fardo:** campo curto ("1,2", à direita) ao lado de um select de unidade ("kg").
- **Cards** (`259-2`): não são clicáveis no Figma; a variante é decisão do acordo (21).
- Medidas finas pelo Figma MCP na implementação (skill `design` §1.1); esta spec fixa comportamento e contrato.

## 4. Recomendações

- **R1** `BaseDecimalInput` sobre o `vue-currency-input` (3.2.2, já no `package.json` e sem uso), montado **em volta do `BaseInput`** (máscara pt-BR testada; visual, `BaseField` e slot de sufixo de graça; nenhuma dependência nova).
- **R2** O `v-model` é **string decimal em ponto fixo** (`"1.500"`), nunca `number` (regra `api-contract`).
- **R3** `BaseSegmentedControl` sobre o `RadioGroup` da Reka (escolha única sempre preenchida, setas e papéis ARIA, como o `BaseOptionCardGroup`).
- **R4** Formatação de decimais por manipulação de string, sem `Number` (valores de até 19 dígitos passam da precisão do `float`).

## 5. Dependências novas

Nenhuma (`vue-currency-input` 3.2.2, `reka-ui`, `@lucide/vue` já instalados).

---

## 6. Especificação técnica

### 6.1. `BaseTextarea`

`inheritAttrs: false`. Props: `rows` (padrão `3`; o usuário ainda redimensiona na vertical); `counter` (padrão `false`; mostra "N/max", precisa do `maxlength` nativo); `invalid`, `disabled`, `readonly` (padrão `false`); `defineModel<string>()`.

- Mesmo padrão do `BaseInput`: atributos nativos (`maxlength`, `placeholder`, `name`) vão para o `<textarea>`; `class` e `style` na raiz; lê o `FIELD_CONTEXT` (id, `aria-describedby`, inválido, obrigatório).
- Visual: as classes de borda, fundo, raio, foco e erro do `BaseInput`, com `py-3`, `resize-y` e `min-h-20`.
- Contador: com `counter` e `maxlength`, `{{ length }}/{{ maxlength }}` em `text-xs text-text-muted`, à direita, abaixo do campo; sem `aria-live` (o leitor recebe o limite pelo `maxlength`).
- Raiz: um único `div` com o campo e o contador (`index.test.ts`).

### 6.2. `BaseDecimalInput`

Props: `places` (padrão `2`, casas máximas digitáveis); `fixed` (padrão `false`; mostra todas as casas, "129,00", como dinheiro; senão "1,5" fica "1,5"); `suffix` (texto à direita dentro do campo, "R$"/"KG"; decorativo); `alignEnd` (padrão `false`; texto à direita); `invalid`, `disabled`, `readonly` (padrão `false`). `defineModel<string | null>({ default: null })`: texto decimal em ponto fixo ("1.500", "129.00") ou `null` se vazio.

**Montagem:** renderiza um `BaseInput` com `ref` e entrega o `ref` ao `useCurrencyInput(options, false)` (por *function ref* `bindInput`, Rev. 3). Opções: `currency: 'BRL'` (exigida, nunca exibida), `currencyDisplay: CurrencyDisplay.hidden`, `locale: 'pt-BR'`, `precision: props.fixed ? props.places : { min: 0, max: props.places }`, `valueRange: { min: 0 }`, `hideGroupingSeparatorOnFocus: false`.

| Regra | Detalhe |
|-------|---------|
| Saída | `watch(numberValue)`: `null` → `model = null`; número → `model = n.toFixed(places)` (`1.5` → `"1.500"` com `places = 3`; `129.5` → `"129.50"` com `places = 2`) |
| Entrada de fora | `watch(model)`: se difere do que o campo representa, `setValue(model === null ? null : Number(model))` (o `Number` só posiciona o valor, até 15 dígitos significativos, folgado para os limites da Inventory 02 §4.2). Em `flush: 'post'` (Rev. 7) |
| `v-model` do `BaseInput` | Recebe `formattedValue ?? ''` e ignora os eventos dele (senão o `v-model` nativo apagaria o texto num re-render sem foco, ex.: ao ganhar o estado de erro; caso 12) |
| Atributos | `inputmode="decimal"`, `autocomplete="off"`, `type="text"`; os demais chegam ao `<input>` pelo `BaseInput` |
| Sufixo | Slot `trailing` do `BaseInput` (`trailingSpace: 'icon'`): `<span aria-hidden="true">` em `text-xs font-semibold uppercase text-text-muted` com `pr-3.5`. Decorativo: o rótulo diz a unidade ("ESTOQUE MÍNIMO (KG)") |
| `alignEnd` | `text-right` no `<input>` (via `align="end"` do `BaseInput`, Rev. 3) |

**Comportamento conferido** (vue-currency-input 3.2.2, jsdom, 2026-10-07):

| Digitado | `places` | Valor | No campo |
|----------|----------|-------|----------|
| "1234,567" | 3 | `1234.567` | "1.234,567" |
| "1,2345" | 3 | `1.234` | "1,234" (casa extra cortada) |
| "1.234" | 3 | `1234` | "1.234" (ponto é milhar em pt-BR) |
| "abc" | 3 | `null` | "" |
| "129,5" | 2, `fixed` | `129.5` | "129,50" |
| `setValue(45.5)` | 3 | `45.5` | "45,5" |

Achados: a biblioteca encontra o `<input>` dentro do `BaseInput` quando recebe o componente pelo `ref`; o `valueRange.max` **não** é aplicado durante a digitação ("9999999" passa; D3); num teste, digitar logo depois de montar, sem foco nem `flushPromises`, devolve `null` (os testes focam antes de digitar).

### 6.3. `BaseSegmentedControl`

`SegmentedOption`: `{ value: string; label: string }`. Props: `options`; `legend` (nome acessível, ou `aria-labelledby`); `block` (largura total, opções iguais); `disabled` (Rev. 5). `defineModel<string>({ required: true })`.

- `RadioGroupRoot` com `orientation="horizontal"` e um `RadioGroupItem` por opção, com texto visível. Sempre há uma opção marcada (não há "desmarcar").
- Visual: trilho `inline-flex rounded-xl bg-surface-muted p-1` com borda `border-border`; opção `h-9 rounded-lg px-3 text-sm font-medium text-text-body` (`px-5` na Rev. 4); marcada `bg-surface text-text shadow-field`; foco `ring-4 ring-focus-ring` no item focado (learn `reka-roving-focus-no-focus-visible-style`). `block`: `flex w-full` e itens `flex-1`.
- Sem opção desabilitada individual (YAGNI); os aprendizados da Reka sobre item desabilitado e setas no jsdom valem para os testes. Fica fora do `BaseField` (nome próprio por `legend`; rótulo visível ligado por `aria-labelledby`).

### 6.4. `BaseStatCard` clicável (**removido na Rev. 8**)

Props `interactive?: boolean` (raiz vira `<button type="button" :aria-pressed="pressed">`, emite `click`) e `pressed?: boolean`. Sem `interactive`, idêntico ao anterior (`div` com `dl`). Com `interactive`: rótulo e valor em dois `<span>` empilhados (nome acessível "Abaixo do mínimo 12"; dentro de `button` não cabe `dl`); `hover:border-border-strong`, `focus-visible:ring-4 focus-visible:ring-focus-ring`, `cursor-pointer`; pressionado `border-primary-soft-border bg-primary-soft ring-1 ring-inset ring-primary-soft-border` (as do `BaseOptionCard` `brand` selecionado). Com `loading`, o botão fica `disabled` até o valor chegar. Rev. 6 acrescenta `suffix` e `h-full`.

### 6.5. `shared/utils/decimal.ts`

Funções puras sobre strings em ponto fixo (formato da API), sem `Number`:

- `formatDecimal(value: string | null, options?: { minPlaces?: number; maxPlaces?: number }): string`: `"1234.5"` → `"1.234,5"`; completa ou arredonda (metade para cima); `null` → `"—"`.
- `formatMoney(value: string | null): string`: `"72480.5"` → `"R$ 72.480,50"` (sempre 2 casas); `null` → `"—"`.
- `multiplyDecimal(a: string, b: string, places: number): string`: a × b exato com `BigInt`, arredondado para cima na metade, em `places` casas (`("10", "1200.0000", 4)` → `"12000.0000"`).
- `compareDecimal` (Rev. 2) e `addDecimal` (Rev. 9).

| Regra | Detalhe |
|-------|---------|
| Entrada | Ponto fixo, como a API manda (`-?\d+(\.\d+)?`); outro formato lança `Error('Invalid decimal text: ...')` (bug de quem chama) |
| `formatDecimal` | Sem opções: mostra as casas que vierem, sem zeros à direita ("12.000" → "12"; "1.500" → "1,5"); `minPlaces` completa com zeros, `maxPlaces` arredonda a metade para cima; zeros além do `minPlaces` saem (Rev. 1) |
| Milhar | Ponto a cada três dígitos da parte inteira ("1234567" → "1.234.567"); sinal preservado |
| `formatMoney` | `R$` + espaço comum + `formatDecimal(value, { minPlaces: 2, maxPlaces: 2 })`. Espaço comum, não o do `Intl`, para os testes compararem texto simples; sem quebra de linha porque as células usam `whitespace-nowrap` |
| `multiplyDecimal` | Converte as duas strings para `BigInt` escalado, multiplica e arredonda. Serve à prévia "10 latas × 1.200 g = 12.000 g" e a "1,2 kg = 1.200 g" (fator 1000); a única conta de decimais no frontend (decisão 24) |

---

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `v-model` do `BaseDecimalInput` em string, com `toFixed(places)` na saída | Formato da API; a conversão `number` → string num só lugar |
| D2 | Passa ao `BaseInput` o texto formatado pela biblioteca | Evita o `v-model` nativo apagar o campo num re-render sem foco |
| D3 | Sem limite máximo durante a digitação | A biblioteca não o aplica (conferido); clamp silencioso esconderia o erro, e o formulário mostra a mensagem |
| D4 | Sufixo decorativo (`aria-hidden`) | A unidade está no rótulo; lida a cada foco seria repetitiva |
| D5 | `BaseStatCard` interativo como botão de alternar (`aria-pressed`) | Liga e desliga um filtro: estado, não navegação (**removido na Rev. 8**) |
| D6 | Decimais por string, não `Intl.NumberFormat` | Precisão (R4); o `Intl` converte para `Number` |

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

Os casos 23 a 25 (e o critério do card interativo) saíram na Rev. 8; ficam listados porque a spec concluída os registra.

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
