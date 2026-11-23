# Inventory 10 — Telas do estoque sem regra de valoração; última compra como informação

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-13) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Inventory 09 |
| Bloqueia     | Transactions 06 |
| Referência   | [ADR-001](../../../docs/inventory/adr/ADR-001-CUSTO-MEDIO-UNICO.md); [acordo do `transactions`](../../../docs/transactions/ACORDO.md) decisões 23 e 24; Inventory 05, 07 e 08 (telas atuais) |

> **Revisão 1 (2026-10-13) — implementação:** fora da lista da §12.1: `views/AddItemView.test.ts` (o caso 39 esperava o cartão "Custo médio" marcado; passa a conferir a ausência do bloco). O critério do navegador (§13) fica para a verificação final do roteiro (V11), por decisão do usuário (2026-10-13).

---

## 1. Objetivo

Levar a ADR-001 às telas do estoque: some a escolha da regra de valoração (cadastro e detalhe), todo custo exibido é o custo médio e o detalhe do insumo mostra a última compra como informação.

## 2. Escopo

**Dentro do escopo**
- Schemas e tipos no contrato da Inventory 09 (`average_cost`, `last_purchase_cost`).
- Cadastro sem os cartões "Custo médio / Última compra".
- Detalhe sem a troca de regra; linha "Última compra" sob os cards.
- Tabela da Visão Geral com o rótulo fixo "Custo médio".
- Histórico continua descrevendo trocas antigas de regra.

**Fora do escopo**
- Modal de movimentação, que também mostra a última compra: Transactions 06.

## 3. Inventário do Figma

Sem frame novo. Os frames `Cadastro de Insumo (Light)` (`277-1352`) e `Visão Geral de Estoque (Light)` (`259-2`) já mostravam "Média dos últimos 3 meses" como único custo; a remoção dos cartões aproxima a tela do Figma. A linha "Última compra" no detalhe segue o estilo das legendas existentes (texto `xs`, `text-text-muted`), sem componente novo.

## 4. Estrutura de arquivos

| Arquivo | Ação | O quê |
|---------|------|-------|
| `features/inventory/schemas/common.schema.ts` | alterar | Sai `valuationMethodSchema` |
| `features/inventory/schemas/item.schema.ts` | alterar | `itemSchema` e `itemListSchema` conforme §6 |
| `features/inventory/schemas/item-form.schema.ts` | alterar | Sai `valuationMethod` dos valores iniciais e do payload |
| `features/inventory/schemas/item-edit.schema.ts` | alterar | Sai `valuationMethod` dos valores vindos do insumo |
| `features/inventory/types.ts` | alterar | Sai `ValuationMethod` e o campo `valuationMethod` de `ItemFormValues`; `Item` e `ItemListItem` seguem os schemas |
| `features/inventory/constants.ts` | alterar | Saem `VALUATION_COST_LABELS`, `VALUATION_ADMIN_HINT` e `'valuationMethod'` de `ITEM_FORM_FIELD_ORDER`; entram `AVERAGE_COST_LABEL = 'Custo médio'` e `LAST_PURCHASE_LABEL = 'Última compra'` |
| `features/inventory/history.ts` | alterar | Rótulos próprios para trocas antigas de regra (§9.4) |
| `features/inventory/service.ts` | alterar | Sai `setValuationMethod` |
| `features/inventory/composables/useUpdateItem.ts` | alterar | Sai `setValuationMethod`; o comentário do topo passa a citar só o §10.1 da Inventory 08 |
| `features/inventory/composables/useCreateItem.ts` | alterar | Sai `valuation_method: 'valuationMethod'` do mapa de campos |
| `features/inventory/components/ItemStockSection.vue` | alterar | Saem a prop `showValuation`, `VALUATION_OPTIONS` e o bloco `form.Field name="valuationMethod"` |
| `features/inventory/components/ItemSummaryCards.vue` | alterar | Card "Custo médio" fixo; linha "Última compra" (§9.2) |
| `features/inventory/components/InventoryItemsTable.vue` | alterar | Legenda do custo com `AVERAGE_COST_LABEL` e `row.average_cost` |
| `features/inventory/views/ItemDetailView.vue` | alterar | Sai o bloco "Método de valoração" e o diálogo de confirmação da troca (§9.3) |
| `features/inventory/views/BaseUnitChangeView.vue` | alterar | Sai `:show-valuation="false"` |
| Testes e stories listados na §12 | alterar | Fixtures e casos |

Conferido com `grep -rnE "valuation|current_cost|VALUATION|Última compra|showValuation"` em `features/inventory/`: a lista cobre todos os usos fora dos testes. Nenhum arquivo fora de `features/inventory/` usa esses símbolos.

## 5. Contrato consumido

Inventory 09 §4: `ItemOut` sem `valuation_method` e `current_cost`, com `average_cost` e `last_purchase_cost` (strings decimais ou `null`); `ItemListOut` sem `valuation_method`, com `average_cost`. A rota `PATCH /items/{id}/valuation-method` não existe mais. O cadastro deixa de enviar `valuation_method`.

## 6. Schemas

```ts
// item.schema.ts
export const itemSchema = z.object({
  // ...
  // valuation_method and current_cost removed (ADR-001)
  average_cost: decimalTextSchema.nullable(),
  last_purchase_cost: decimalTextSchema.nullable(),
  stock_value: decimalTextSchema.nullable(),
  // ...
})

export const itemListSchema = z.object({
  // ...
  average_cost: decimalTextSchema.nullable(),
  stock_value: decimalTextSchema.nullable(),
  // ...
})
```

## 7. Dados

Sem consulta nova. As consultas existentes (`inventoryKeys`) não mudam.

## 8. Rota e navegação

Sem mudança.

## 9. Componentes

### 9.1. Cadastro (`ItemStockSection`)

O bloco "Método de valoração" sai. O cabeçalho da seção continua "Estoque & Valoração" / "Estoque inicial, custo e limites de reposição.". A ordem de foco por erro (`ITEM_FORM_FIELD_ORDER`) perde `valuationMethod`.

### 9.2. Detalhe — cards (`ItemSummaryCards`)

- O segundo card passa a ter sempre o rótulo **"Custo médio"** e o valor de `item.average_cost` ("—" quando `null`).
- Abaixo da linha de cards, só para quem vê custos (`showCosts`): `<p data-part="last-purchase" class="text-xs text-text-muted">` com **"Última compra: R$ 10,75 / kg"** (`formatUnitCost(item.last_purchase_cost, item.unit)`) ou **"Última compra: sem compras"** quando `last_purchase_cost` é `null`.

### 9.3. Detalhe — seção de estoque (`ItemDetailView`)

- Sai o bloco `data-field="valuationMethod"` (cartões, dica do não admin), `VALUATION_OPTIONS`, `pendingMethod`, `shownMethod`, `chooseMethod`, `methodOpen`, `confirmMethod` e o `BaseConfirmDialog` da troca.
- O cabeçalho da seção passa de "Estoque & Valoração" / "Regra de valoração e limites de reposição." para **"Limites de estoque"** / **"Mínimo e máximo usados no nível de estoque."**

### 9.4. Histórico (`history.ts`)

O texto de uma troca antiga continua igual: "Regra de valoração: Custo médio → Última compra". Como `VALUATION_COST_LABELS` sai de `constants.ts`, o `history.ts` declara o próprio mapa:

```ts
// Old audit entries only: the valuation rule was removed (ADR-001), the log keeps its changes
const LEGACY_VALUATION_LABELS: Record<string, string> = {
  moving_average: 'Custo médio',
  last_purchase: 'Última compra',
}
```

Valor fora do mapa cai no texto bruto, como hoje (`text(value)`).

### 9.5. Tabela (`InventoryItemsTable`)

A legenda sob o valor passa a ser sempre **"Custo médio: R$ 20,00 / kg"**, lendo `row.average_cost`.

## 10. Ações e erros

Sem ação nova. A troca de regra some; nenhum código de erro novo.

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Última compra como linha de texto sob os cards, não como quarto card | É informação de apoio (ADR-001), não um número do estoque; um quarto card disputaria atenção com saldo e valor |
| D2 | O histórico mantém o mapa de rótulos dentro de `history.ts` | Registros antigos da auditoria nunca mudam; o mapa não volta a ser usado por outra tela |
| D3 | A seção do detalhe muda de título | Sem a regra, "Valoração" ficaria sem conteúdo |

## 12. Ajustes em outras specs

Notas de revisão a acrescentar ao concluir:
- **Inventory 05:** "Revisão N (data) — ADR-001: a legenda do custo na tabela é sempre 'Custo médio' (Inventory 10)."
- **Inventory 07:** "Revisão N — ADR-001: os cartões de método de valoração saíram do cadastro (Inventory 10)."
- **Inventory 08:** "Revisão N — ADR-001: a troca de regra saiu do detalhe; a seção virou 'Limites de estoque' e a linha 'Última compra' entrou sob os cards (Inventory 10)."

### 12.1. Testes e stories existentes que mudam

| Arquivo | Mudança |
|---------|---------|
| `components/components.test.ts` | Fixture com `average_cost`; o caso da legenda "Última compra: R$ 20,00 / kg" vira o caso 03 |
| `components/item-form.test.ts` | O caso da ordem de foco e o dos cartões lado a lado saem; entra o caso 01 |
| `schemas/schemas.test.ts`, `schemas/item-edit.schema.test.ts`, `schemas/item-form.schema.test.ts` | Fixtures sem `valuation_method`, com `average_cost`/`last_purchase_cost`; o payload esperado do cadastro sem `valuation_method` |
| `views/ItemDetailView.test.ts` | Saem os casos da dica do não admin e da troca de regra (linhas 200–215 e 315–336 hoje); entram os casos 04 a 06 |
| `views/InventoryView.test.ts`, `views/BaseUnitChangeView.test.ts`, `composables/useItemStatusActions.test.ts` | Fixtures |
| `history.test.ts` | O caso da troca de regra continua com o mesmo texto esperado (caso 07) |
| `views/*.stories.ts` | Fixtures com `average_cost` e `last_purchase_cost` |

## 13. Critérios de aceite

- [x] `grep -rnE "valuation_method|valuationMethod|current_cost|VALUATION_" frontend/src` só encontra o `LEGACY_VALUATION_LABELS` e o `case 'valuation_method'` de `history.ts`.
- [x] Cadastro sem os cartões de método, enviando o corpo sem `valuation_method` (caso 02).
- [x] Detalhe com "Custo médio", linha "Última compra" e sem troca de regra; cozinheiro sem custos nem a linha.
- [x] Casos da §14, `vue-tsc --noEmit`, `npm run lint` e a suíte do frontend verdes.
- [x] Conferido no navegador (skill `verify`): cadastro e detalhe de um insumo como admin e como cozinheiro. **Feito na verificação final da série `transactions` (V11, 2026-10-13).**

## 14. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `components/item-form.test.ts` | Seção de estoque do cadastro | Não há `[data-field="valuationMethod"]` nem `role="radiogroup"` de método |
| 02 | `schemas/item-form.schema.test.ts` | `toCreateItemPayload` de um formulário válido | Payload sem a chave `valuation_method` |
| 03 | `components/components.test.ts` | Linha da tabela com `average_cost: '20.0000'` | Legenda "Custo médio: R$ 20,00 / kg"; com `average_cost: null`, sem legenda |
| 04 | `views/ItemDetailView.test.ts` | Admin abre o detalhe | Card "Custo médio" com "R$ 10,75" e sufixo "/ kg"; sem cartões de método; seção "Limites de estoque" |
| 05 | `views/ItemDetailView.test.ts` | `last_purchase_cost: '12.0000'` e depois `null` | "Última compra: R$ 12,00 / kg"; depois "Última compra: sem compras" |
| 06 | `views/ItemDetailView.test.ts` | Cozinheiro (`average_cost`, `last_purchase_cost` e `stock_value` `null`) | Só o card de saldo; sem `[data-part="last-purchase"]` |
| 07 | `history.test.ts` | Entrada com `valuation_method: { from: 'moving_average', to: 'last_purchase' }` | "Regra de valoração: Custo médio → Última compra" |
| 08 | `schemas/schemas.test.ts` | `itemSchema` com `average_cost` e `last_purchase_cost` nulos; e com `valuation_method` sobrando | Aceito nos dois casos (chave extra descartada pelo zod) |
