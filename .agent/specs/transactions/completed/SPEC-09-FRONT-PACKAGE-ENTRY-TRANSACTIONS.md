# Transactions 09 — Embalagem na Entrada do modal (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-14) — revisão 1 |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Transactions 08 (com a revisão da §12), Transactions 06, Transactions 07 |
| Bloqueia     | Remodelação do modal (etapa B) |
| Referência   | [acordo](../../docs/transactions/ACORDO.md) decisões 41, 22 (revisada), 20 e 35; Figma `Entrada de Estoque (Slide Lateral Light)` (`317-585`, bloco `317:1066`; [`LINKS.md`](../../docs/transactions/figma/LINKS.md)) |

> **Revisão 1 (2026-10-14) — implementação e validação visual contra o Figma (pedida pelo usuário):** (1) **Bug achado na revisão:** com `PACKAGE_INACTIVE`, o painel guardava o erro do seletor e logo depois desmarcava a embalagem, e o `set` do campo apaga o erro do servidor dele: a mensagem nunca aparecia. O painel agora desmarca antes de guardar os erros; caso novo no `MovementDrawer.test.ts`. (2) **Quadro de equivalência** alinhado ao frame `317:1079`: texto de 11 px (`text-2xs`), fundo `surface-muted`, borda a 70%, `p-3` (42 px de altura, como o Figma); o trecho em negrito usa `text-text`, porque o slate-800 do Figma não tem token. (3) **Quadro do total da Entrada em duas linhas**, como o `317:1142` ("Valor total da entrada" e a conta embaixo, o valor à direita): com o nome da embalagem, o valor quebrava e saía cortado. (4) **Painel com 500 px** (`BaseDrawer` ganhou `width="xl"`, decisão do usuário): o alternador "Preço por Caixa 12 kg / Valor total das embalagens" passava 22 px da largura dos campos; agora sobra 18 px. Nomes de embalagem muito longos (até 60 caracteres) ainda podem passar; o `BaseSegmentedControl` não quebra nem corta texto. (5) O caso 14 passou de primeira: o aviso já usa o `quantity_unit` da API. (6) A story "Entrada" ganhou a caixa pela fixture (`movementItem()` com `BOX` e `OLD_BUNDLE`), sem mudar o arquivo da story.

---

## 1. Objetivo

No modal "Nova Movimentação", deixar a Entrada ser lançada por uma embalagem ativa do insumo:
- o seletor "Tipo de embalagem / unidade" lista as unidades e as embalagens;
- o quadro de equivalência mostra quanto uma embalagem vale no estoque;
- a quantidade passa a ser de embalagens, e o preço, por embalagem.

A prévia do saldo, o total, a última compra e o aviso de preço passam a fazer a conta pela embalagem.

O diálogo de estorno também passa a calcular certo o efeito de uma linha lançada por embalagem.

## 2. Escopo

**Dentro do escopo**
- Seletor de unidade ou embalagem, em linha própria, acima da quantidade, nos quatro tipos. Embalagens só na Entrada.
- Quadro de equivalência quando há embalagem escolhida.
- Regras do formulário: quantidade inteira de embalagens e quantidade exata no estoque, com as mensagens da API.
- Custo por embalagem: preço, total, equivalente por unidade, última compra e aviso de preço.
- Erros novos da API (`PACKAGE_NOT_FOUND`, `PACKAGE_INACTIVE`, `PACKAGE_QUANTITY_NOT_EXACT`).
- Efeito do estorno pela quantidade no estoque (`stock_quantity`, revisão da Transactions 08 na §12).

**Fora do escopo**
- Organização visual do modal no padrão do Figma: quadros "inteligentes", atalhos, aviso amarelo, ordem do "Responsável" e cores dos cartões de tipo ficam na remodelação (etapa B). Esta spec só põe o seletor em linha própria, que já é o desenho do Figma.
- Embalagem na Saída, na Perda e no Ajuste; criar embalagem pelo modal (decisão 41).
- Tabela e painel de detalhes: já mostram `quantity_unit` e `unit_cost` como vêm da API ("+2 Caixa 12 kg", "R$ 1.080,00 / Caixa 12 kg"); sem mudança.

## 3. Inventário do Figma

| No frame (`317:1066` a `317:1084`) | Na tela | Motivo |
|------------------------------------|---------|--------|
| Rótulo "Tipo de embalagem / unidade", seletor em largura total | Igual, só na Entrada; nos outros tipos o rótulo é "Unidade" | Decisão 41: embalagem só na Entrada |
| Opção "Unidade Padrão / Estoque (kg) • Padrão do Sistema" | As unidades da grandeza, com a de exibição marcada e escolhida por padrão ("Quilograma (kg) • Padrão do estoque", "Grama (g)"), e depois as embalagens ativas: "Caixa 12 kg (12 kg)" | Mesmas opções de unidade da Transactions 06 §9.4, com a marca do Figma (decisão do usuário, 2026-10-14); embalagem com o valor no estoque |
| Quadro "Equivalência: 1 Unidade Base = 1,00 kg no estoque", com ícone de setas | "Equivalência: **1 Caixa 12 kg = 12 kg** no estoque", com `ArrowLeftRight`, só com embalagem escolhida | Com unidade, o quadro repetiria o que o campo diz |
| "Quantidade da movimentação", "Unidade selecionada: KG" e sufixo "KG" | Rótulo "Quantidade" com sufixo da unidade; com embalagem, rótulo "Quantidade de embalagens", sem sufixo | O nome da embalagem (até 60 caracteres) não cabe no sufixo; "Unidade selecionada" entra na etapa B |
| "Custo unitário de aquisição", "Base: R$ / kg" | Alternador "Preço por {embalagem}" / "Valor total" e "Equivale a R$ 90,00 / kg" sob o campo | Decisão 41: preço por embalagem, com o equivalente |

## 4. Estrutura de arquivos

```
frontend/src/features/movements/
├── schemas/movement.schema.ts           # ALTERAR — packages no movementItemSchema; stock_quantity no movementSchema (§6.1)
├── schemas/movement-form.schema.ts      # ALTERAR — packageId, regras, payload e prévia (§6.2)
├── types.ts                             # ALTERAR — MovementPackage; payload da Entrada com package_id (§6.1)
├── constants.ts                         # ALTERAR — textos da §9
├── utils.ts                             # ALTERAR — inputToDisplay, displayPerInput, isExactInBase (§7)
├── components/
│   ├── MovementQuantityField.vue        # ALTERAR — seletor, equivalência, quantidade de embalagens (§9.1)
│   ├── MovementCostSection.vue          # ALTERAR — custo por embalagem (§9.2)
│   ├── MovementDrawer.vue               # ALTERAR — packageId no formulário, troca de tipo e de insumo (§9.3)
│   ├── ReversalDialog.vue               # ALTERAR — efeito pelo stock_quantity (§9.4)
│   └── MovementDrawer.stories.ts        # ALTERAR — insumo com embalagem na story "Entrada"
├── composables/useCreateMovement.ts     # ALTERAR — códigos novos e campo package_id (§10)
└── fixtures.ts                          # ALTERAR — movementItem com packages; movement com stock_quantity
```

**Testes que quebram e o que fazer:**
- `views/MovementsView.test.ts:184` monta um insumo à mão, sem `packages`: passa a usar `movementItem()`.
- Os testes que usam `movement()` e `movementItem()` passam a receber `stock_quantity` e `packages` pelas fixtures.
- Os casos 07 a 10 da Transactions 06 (`MovementQuantityField.test.ts`) procuram o seletor pelo rótulo "Unidade", que continua nos tipos de baixa. Na Entrada, o rótulo vira "Tipo de embalagem / unidade": o caso 10 usa a Saída, ou procura o novo rótulo.

## 5. Contrato consumido

| Endpoint | Uso |
|----------|-----|
| `GET /inventory/items/{item_id}` | `packages` (`id`, `name`, `factor` na base, `factor_display`, `is_active`), já existente (Inventory 04) |
| `POST /inventory/movements` | Entrada com `package_id` no lugar de `unit` (Transactions 08 §4.1) |
| `GET /inventory/movements` e a resposta do estorno | `stock_quantity` (Transactions 08, revisão da §12) |

## 6. Schemas

### 6.1. API (`movement.schema.ts`, `types.ts`)

```ts
export const movementPackageSchema = z.object({
  id: z.uuid(),
  name: z.string(),
  factor: decimalTextSchema, // base unit per package, 4 places
  is_active: z.boolean(),
})

export const movementItemSchema = z.object({
  // ...fields of today
  packages: z.array(movementPackageSchema),
})

export const movementSchema = z.object({
  // ...fields of today
  stock_quantity: decimalTextSchema.nullable(), // signed, in the item's display unit (Transactions 08 rev. 1)
})
```

`types.ts`: `MovementPackage = z.infer<typeof movementPackageSchema>` e `BaseUnit = MovementItem['base_unit']` (`'g' | 'ml' | 'un'`, ainda sem nome no frontend). A variante `purchase` do `CreateMovementPayload` vira `({ unit: Unit } | { package_id: string })` somada aos campos de hoje.

### 6.2. Formulário (`movement-form.schema.ts`)

`MovementFormValues` ganha `packageId: string | null` (padrão `null`). `unit` e `packageId` nunca estão preenchidos juntos. `MovementContext` passa a levar o que as regras precisam da embalagem:

```ts
export interface MovementContext {
  unit: Unit
  stock: string
  baseUnit: 'g' | 'ml' | 'un'
  packages: MovementPackage[]
}
```

Regras novas, no `superRefine`, quando `packageId` está preenchido (no lugar da regra de g e ml):

| Condição | Campo | Mensagem |
|----------|-------|----------|
| Quantidade com casas | `quantity` | "Informe a quantidade de embalagens sem casas decimais." |
| `quantity × factor` não exato na base (`isExactInBase`) | `quantity` | "Com esta embalagem, a quantidade não fecha num valor exato do estoque. Lance pela unidade." |
| `packageId` fora de `context().packages` ativas | `packageId` | "Escolha a unidade ou a embalagem." |
| Nem `unit` nem `packageId` (com insumo escolhido) | `unit` | "Escolha a unidade ou a embalagem." |

`toCreateMovementPayload`:
- na Entrada, manda `package_id` quando há embalagem e `unit` quando não há;
- nos outros tipos, sempre `unit`.

`previewBalance` converte pela embalagem quando há uma (`inputToDisplay`, §7).

## 7. Utilitários (`utils.ts`)

```ts
/** What the user typed in: a unit or a package (decision 41). */
export type MovementInput = { unit: Unit } | { package: MovementPackage }

/** A typed quantity in the item's display unit, 3 places: 2 "Caixa 12 kg" (12000 g) → "24.000". */
export function inputToDisplay(quantity: string, input: MovementInput, item: { unit: Unit; base_unit: BaseUnit }): string

/** How many display units one typed unit or package is worth, 7 places: kg → "1", g → "0.001", Caixa 12 kg → "12". For prices only. */
export function displayPerInput(input: MovementInput, item: { unit: Unit; base_unit: BaseUnit }): string

/** Whole grams and milliliters; units with up to 3 places (same rule as the API, Transactions 08 §6.1). */
export function isExactInBase(baseQuantity: string, baseUnit: BaseUnit): boolean
```

`inputToDisplay` com embalagem faz `toUnit(multiplyDecimal(quantity, factor, 4), base_unit, item.unit)`. O `factor` vem na base, e é ele que a API grava. O `factor_display` não entra, porque vem arredondado em 3 casas.

## 8. Dados

Sem consulta nova: as embalagens vêm no detalhe do insumo, que o modal já busca (`useMovementItem`). Só as ativas viram opção.

## 9. Componentes

### 9.1. `MovementQuantityField`

**Props novas:**
- `kind: MovementKind`, para saber se é Entrada;
- `packageId: string | null`.

**Emite** `update:packageId`, além dos eventos de hoje.

**Seletor:** um `BaseSelect` em linha própria, em largura total, acima da quantidade.

| Tipo | Rótulo | Opções |
|------|--------|--------|
| Entrada | "Tipo de embalagem / unidade" | As unidades da grandeza e depois as embalagens ativas ("Caixa 12 kg (12 kg)") |
| Saída, Perda e Ajuste | "Unidade" | Só as unidades, como hoje |

- **Padrão:** ao escolher o insumo, o seletor vem com a unidade de exibição do insumo (a do estoque, como "kg"; nunca a base `g`/`ml`), como já faz hoje. Essa opção leva a marca " • Padrão do estoque" nos quatro tipos ("Quilograma (kg) • Padrão do estoque").
- O valor de uma embalagem no `BaseSelect` é `package:{id}`.
- O texto entre parênteses na opção é o fator em unidade de exibição, com até 4 casas e sem zeros à direita.
- Escolher uma embalagem emite `update:packageId` com o id e `update:unit` com `null`. Escolher uma unidade faz o contrário.
- Qualquer troca limpa a quantidade, como hoje.
- Sem embalagem ativa, a Entrada mostra só as unidades, com a dica "Sem embalagens ativas. Cadastre no detalhe do insumo." (`hint` do `BaseField`).

**Equivalência:** com embalagem escolhida, mostra logo abaixo do seletor um quadro (`bg-surface-subtle`, borda, `rounded-xl`):
- ícone `ArrowLeftRight`;
- texto "Equivalência: **1 Caixa 12 kg = 12 kg** no estoque", com o nome da embalagem e o fator em unidade de exibição.

**Quantidade:**
- Com embalagem: rótulo "Quantidade de embalagens", 0 casas, sem sufixo, `key` com o id da embalagem.
- Com unidade: igual a hoje.

**Prévia:** com embalagem, "Entrada: +2 Caixa 12 kg (24 kg) · Novo saldo: 69,5 kg".

**"Tudo":** sem mudança, porque só aparece nas baixas, que não têm embalagem.

### 9.2. `MovementCostSection`

**Prop nova:** `package: MovementPackage | null`. O preço passa a ser por "unidade de entrada": a unidade digitada ou a embalagem.

| Elemento | Com unidade (hoje) | Com embalagem |
|----------|--------------------|---------------|
| Alternador | "Preço por kg" / "Valor total" | "Preço por Caixa 12 kg" / "Valor total das embalagens" |
| Rótulo do campo | "Preço por kg" ou "Valor total" | "Preço por Caixa 12 kg" ou "Valor total das embalagens" |
| Quadro no modo total | "Preço por kg · R$ 100,00" | "Preço por Caixa 12 kg · R$ 1.080,00" e o equivalente "Equivale a R$ 90,00 / kg" |
| Sob o campo | "Última compra: R$ 89,90 / kg" | "Equivale a R$ 90,00 / kg" e "Última compra: R$ 1.078,80 / Caixa 12 kg" |
| Quadro | "Valor total da entrada · 15 kg × R$ 100,00" | "Valor total da entrada · 2 Caixa 12 kg × R$ 1.080,00" → "R$ 2.160,00" |
| Aviso de preço (decisão 35) | Contra a última compra por kg | Contra a última compra por embalagem: "Preço 60% acima da última compra (R$ 1.078,80 / Caixa 12 kg). Confira antes de confirmar." |

**Contas:**
- A última compra por embalagem é `last_purchase_cost × displayPerInput`, com 4 casas.
- O equivalente por unidade de exibição é `preço ÷ displayPerInput`. É só exibição, então pode usar `Number(...).toFixed(4)`, como o preço do modo "Valor total" já faz (Transactions 06 D3).
- O equivalente aparece só com preço maior que zero.

### 9.3. `MovementDrawer`

- **Props:** passa `kind`, `packageId` e a embalagem escolhida (buscada pelo id em `item.packages`) aos dois componentes acima.
- **Contexto do formulário:** inclui `baseUnit` e `packages`.
- **Troca de tipo:** saindo da Entrada com embalagem escolhida, `packageId` vira `null`, a unidade volta para a de exibição do insumo e a quantidade é limpa.
- **Troca de insumo:** limpa `packageId`, como já limpa a unidade e a quantidade.
- **Erros:** o seletor mostra o erro de `unit` ou de `packageId`, o que houver.

### 9.4. `ReversalDialog`

O efeito no saldo usa `movement.stock_quantity`, a quantidade com sinal na unidade de exibição, no lugar de converter `quantity` e `quantity_unit`:
- o saldo depois do estorno passa a ser `stock − stock_quantity`;
- isso vale para toda linha, não só as de embalagem;
- com `stock_quantity` nulo (linha da troca de unidade base, que não é estornável), não há efeito a mostrar.

Sai o `typedUnit`, que quebraria com "Caixa 12 kg" como `quantity_unit`.

## 10. Ações e erros

| Código | Na tela |
|--------|---------|
| `PACKAGE_NOT_FOUND` | Alerta "Esta embalagem não existe mais. Escolha outra.", recarrega o insumo e limpa a embalagem (volta à unidade de exibição) |
| `PACKAGE_INACTIVE` | Erro no seletor "Esta embalagem está inativa. Escolha outra ou reative-a no cadastro do insumo." (a mensagem da API); recarrega o insumo e limpa a embalagem |
| `PACKAGE_QUANTITY_NOT_EXACT` | Erro no campo da quantidade, com a mensagem da API |

O `MovementFeedback` ganha `dropPackage: boolean`, e o mapa `FIELDS` ganha `package_id → packageId`. O `PACKAGE_QUANTITY_NOT_EXACT` passa pelo mesmo caminho do `UNIT_NOT_ALLOWED` (campos).

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Um seletor só para unidade e embalagem, com o valor `package:{id}` | É o campo do Figma ("Tipo de embalagem / unidade"); o formulário guarda `unit` e `packageId` separados, como a API |
| D2 | O seletor sai da grade com a quantidade e fica em linha própria nos quatro tipos | Nomes de embalagem não cabem na coluna de 11rem; já é o desenho do Figma, que a etapa B só estiliza |
| D3 | Quadro de equivalência só com embalagem | "1 kg = 1 kg" não informa nada |
| D4 | Quantidade de embalagens sem sufixo e com rótulo próprio | Nome longo no sufixo cobriria o número |
| D5 | As contas da embalagem usam o `factor` na base, nunca o `factor_display` | É o fator que a API grava; o de exibição vem arredondado |
| D6 | O estorno calcula o efeito pelo `stock_quantity` da API | `quantity_unit` de uma linha por embalagem é um nome, sem conversão possível na tela; o fator pode ter mudado desde o lançamento |

## 12. Ajustes em outras specs

- **Transactions 08 — Revisão 1 (aprovada e aplicada em 2026-10-14):** o `MovementOut` ganha `stock_quantity`, a quantidade com sinal na unidade de exibição do insumo (3 casas).
  - Vem nula nas linhas da troca de unidade base (Transactions 02 D5), igual ao `balance_after`.
  - Calculada em `build_movement_outs` como `None if old_base else to_display(movement.quantity, unit)`.
  - Casos novos:
    - no caso 26, `stock_quantity` `24.000`;
    - na Saída de 500 g do caso 08 da Transactions 02, `-0.500`;
    - no estorno do caso 21, `-24.000`.
  - Arquivos: `schemas/movements.py` (`MovementOut`) e `services/movements.py`.
- **Transactions 06:** nota de revisão — "O seletor de unidade sai da grade e vira 'Tipo de embalagem / unidade' na Entrada (Transactions 09)."
- **Transactions 07:** nota de revisão — "O efeito no saldo usa `stock_quantity` (Transactions 09 §9.4)."

## 13. Critérios de aceite

- [x] Entrada por embalagem enviada com `package_id`, sem `unit`, e aviso "Entrada de 2 Caixa 12 kg de Filé mignon registrada.".
- [x] Seletor, equivalência, prévia, total, equivalente por kg, última compra e aviso de preço pela embalagem (casos da §14).
- [x] Embalagens inativas não aparecem; sem embalagem ativa, a dica aparece.
- [x] Erros novos da API no lugar certo (§10).
- [x] Efeito do estorno correto numa linha por embalagem e numa por unidade.
- [x] `vue-tsc --noEmit`, `npm run lint` e a suíte do frontend verdes.
- [ ] Conferido no navegador (skill `verify`) com uma Entrada por embalagem e o estorno dela. **Na verificação final da etapa** (o modal foi conferido no Storybook contra o Figma em 2026-10-14; o fluxo com a API, não).

## 14. Casos de teste

Insumo base: `movementItem()` (Filé mignon, base g, exibição kg, 45,5 kg, custo médio e última compra R$ 89,90/kg) com as embalagens "Caixa 12 kg" (fator `12000.0000`, ativa) e "Fardo antigo" (fator `5000.0000`, inativa).

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `utils.test.ts` | `inputToDisplay("2", caixa, filé)`; `("500", { unit: 'g' }, filé)` | `"24.000"`; `"0.500"` |
| 02 | `utils.test.ts` | `displayPerInput(caixa, filé)`; `({ unit: 'g' }, filé)` | `"12"`; `"0.001"` (comparar com `compareDecimal`) |
| 03 | `utils.test.ts` | `isExactInBase("999.9999", 'g')`, `("1000.0000", 'g')`, `("5.0010", 'un')`, `("2.5005", 'un')` | `false`, `true`, `true`, `false` |
| 04 | `schemas/movement-form.schema.test.ts` | Entrada com embalagem e quantidade "1.5"; com "Pote" de fator `333.3333` e 3 potes; com embalagem inativa; sem unidade nem embalagem | As quatro mensagens da §6.2, nos campos da tabela |
| 05 | `schemas/movement-form.schema.test.ts` | `toCreateMovementPayload` da Entrada com embalagem; da Saída | `package_id` sem `unit`; `unit` sem `package_id` |
| 06 | `components/MovementQuantityField.test.ts` | Entrada com o filé | Rótulo "Tipo de embalagem / unidade"; opções "Quilograma (kg) • Padrão do estoque", "Grama (g)", "Caixa 12 kg (12 kg)"; "Fardo antigo" ausente |
| 07 | `components/MovementQuantityField.test.ts` | Escolher "Caixa 12 kg" e digitar 2 | Emite `packageId` e `unit` `null`; quadro "Equivalência: 1 Caixa 12 kg = 12 kg no estoque"; rótulo "Quantidade de embalagens"; prévia "Entrada: +2 Caixa 12 kg (24 kg) · Novo saldo: 69,5 kg" |
| 08 | `components/MovementQuantityField.test.ts` | Saída com o filé; insumo sem embalagem ativa na Entrada | Rótulo "Unidade" e só unidades; dica "Sem embalagens ativas. Cadastre no detalhe do insumo." |
| 09 | `components/MovementCostSection.test.ts` | Entrada de 2 caixas a R$ 1.080,00 | Alternador "Preço por Caixa 12 kg"; "Equivale a R$ 90,00 / kg"; "Última compra: R$ 1.078,80 / Caixa 12 kg"; quadro "2 Caixa 12 kg × R$ 1.080,00" e "R$ 2.160,00" |
| 09b | `components/MovementCostSection.test.ts` | Mesma Entrada no modo "Valor total das embalagens" com R$ 2.160,00 | Rótulo "Valor total das embalagens"; quadro "Preço por Caixa 12 kg · R$ 1.080,00"; "Equivale a R$ 90,00 / kg" |
| 10 | `components/MovementCostSection.test.ts` | Entrada de 2 caixas a R$ 2.000,00 | "Preço 85% acima da última compra (R$ 1.078,80 / Caixa 12 kg). Confira antes de confirmar." |
| 11 | `components/MovementDrawer.test.ts` | Entrada com caixa escolhida; trocar para Saída | Seletor volta a "Quilograma (kg)"; quantidade vazia; rótulo "Unidade" |
| 12 | `composables/useCreateMovement.test.ts` | `PACKAGE_NOT_FOUND`; `PACKAGE_INACTIVE`; `PACKAGE_QUANTITY_NOT_EXACT` | Alerta e `dropPackage` + `reloadItem`; erro em `packageId` e `dropPackage` + `reloadItem`; erro em `quantity` |
| 13 | `components/ReversalDialog.test.ts` | Estorno de Entrada de 2 caixas (`stock_quantity` `24.000`) com saldo 69,5 kg; estorno de Saída de 500 g (`-0.500`) com saldo 45 kg | "passa de 69,5 kg para 45,5 kg"; "passa de 45 kg para 45,5 kg" |
| 14 | `views/MovementsView.test.ts` | Entrada por embalagem com sucesso | Aviso "Entrada de 2 Caixa 12 kg de Filé mignon registrada." |

