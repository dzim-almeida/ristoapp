# Inventory 21 — Insumos semi-preparados: filtros, custo e detalhe (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-10) — revisão 1 |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Inventory 16–20 (concluídas) |
| Bloqueia     | — |
| Referência   | [acordo da revisão](../../../docs/production/revisao/ACORDO.md) decisões R1 a R4 · [PDF](../../../docs/production/revisao/ESTOQUE_onlinenotepad.io.pdf) seção "Insumos" |

> **Revisão 1 (2026-11-10) — implementação:** o que foi feito difere da §3 e da §6 em quatro pontos. (1) Custo: `displayUnitCost` em `features/inventory/utils.ts` mostra 2 casas e converte g → kg e **ml → L** (o mesmo problema de unidade pequena; a spec só citava o grama). `formatCostAmount` saiu. (2) `MovementCostSection.vue` e o `formatUnitCost` das movimentações **não mudaram**: lá o custo é por unidade digitada (inclusive embalagem) e alimenta o preço da compra; fica registrado como possível ajuste futuro. (3) Categoria: com a visão de semi-preparados o filtro oferece "Todas as categorias" e "Semi-preparados" (constante `SEMI_PREPARED_CATEGORY_NAME`, espelho do backend), e trocar o tipo limpa a categoria escolhida. (4) Detalhe: a linha "Última compra" some no semi-preparado (`ItemSummaryCards.vue`, não `ItemDetailView.vue`); o bruto já não mostrava custo teórico. O aviso em linha veio da UI 10, sem mudar a tela. Fora da lista: `InventoryFilters.vue`, `ItemSummaryCards.vue`, `constants.ts`, `composables/useInventoryFilters.ts`.

## 1. Objetivo

Corrigir quatro pontos da tela de insumos apontados na revisão: ordem e conteúdo dos filtros de semi-preparados, precisão do custo médio, exibição do valor por grama e a regra do que cada tipo de insumo mostra no detalhe (R1 a R4).

## 2. Escopo

**Dentro do escopo**
- Filtro de nível de estoque antes do filtro de status, na lista de insumos.
- Quando o filtro de categoria estiver com a opção de semi-preparados, a lista de categorias mostra só "Semi-preparados".
- Custo médio exibido com 2 casas decimais (R3). Nenhum cálculo muda.
- Valor por unidade de massa exibido por kg quando a unidade do insumo for grama (R3, P1).
- Detalhe do insumo: semi-preparado sem "Última compra" e com "Custo teórico da ficha"; bruto o contrário (R4).
- Tip de semi-preparados em linha (R12, via componente de UI 10).

**Fora do escopo**
- Mudança no cálculo do custo médio ou na precisão guardada no banco: fora (R3).
- Filtros novos além dos descritos: fora.
- Entrada de semi-preparado por compra: já bloqueada, não muda (`PURCHASE_DISABLED_HINT`).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/inventory/components/InventoryItemsTable.vue` | alterar | Ordem dos filtros (nível antes de status) · categoria "Semi-preparados" como única opção do tipo · tip inline (linha ~159) |
| `frontend/src/features/inventory/views/InventoryView.vue` | alterar | Texto de apoio dos semi-preparados (linha ~133) passa a usar o tip de UI 10 |
| `frontend/src/features/inventory/views/ItemDetailView.vue` | alterar | Bloco de custo: semi-preparado mostra custo teórico e esconde "Última compra"; bruto o contrário |
| `frontend/src/features/inventory/utils.ts` (ou o arquivo de formatação de custo do módulo, a confirmar) | alterar | `formatUnitCost` com 2 casas e conversão g → kg para exibição |
| `frontend/src/features/movements/components/MovementCostSection.vue` | alterar | Usa `toFixed(4)` (linhas 111 e 119): passa a exibir 2 casas; o valor enviado ao backend não muda |
| `frontend/src/features/inventory/**/*.spec.ts` | alterar/criar | Testes dos casos abaixo |

Arquivos a localizar antes de implementar (grep): o componente de filtro de nível de estoque e a lista de categorias. Se o filtro estiver em um componente compartilhado com insumos brutos, a mudança é só para o tipo semi-preparado.

## 4. Contrato consumido

Sem endpoint novo. A tela usa `GET /inventory/items` e `GET /inventory/items/{id}` como hoje. O campo `unit` (`g`, `kg`, `ml`, `l`, `un`, …) define a conversão de exibição.

## 5. Schemas

Sem alteração de schema. Se o detalhe não receber o custo teórico no mesmo payload, a spec para e vira divergência (`AGENT.md` §7): não se chama outra rota sem combinar.

## 6. Especificação técnica

### 6.1. Ordem e categoria dos filtros (R2)

Ordem: `Nível de estoque` → `Status` → demais filtros. Para o tipo semi-preparado, a lista de categorias recebe uma única opção, "Semi-preparados". Ao trocar o tipo para semi-preparado, a categoria selecionada que não existir mais é limpa.

### 6.2. Formatação de custo (R3)

```ts
// English identifiers; the text shown is pt-BR (AGENT.md §7)
export function formatUnitCost(value: string, unit: Unit): string {
  // Display only: 2 decimal places. The stored value keeps its precision.
  if (unit === 'g') return `${formatMoney(perKilogram(value))}/kg`
  return `${formatMoney(value)}/${UNIT_LABELS[unit]}`
}
```

`perKilogram` multiplica por 1000 com a aritmética decimal que o projeto já usa (`composition.ts`), não com `Number`. O custo por grama não é arredondado antes da conversão.

### 6.3. Detalhe do produto (R4)

| Campo | Semi-preparado | Bruto |
|-------|----------------|-------|
| Última compra | oculto | exibido |
| Custo teórico da ficha | exibido | oculto |

O rótulo do campo de custo é "Custo teórico da ficha" para o semi-preparado e "Preço da última compra" para o bruto.

## 7. Decisões desta spec

1. A precisão exibida muda; a precisão guardada e o cálculo não (R3). Motivo: o PDF pede 2 casas, e o cálculo depende de mais casas para não acumular erro.
2. Custo por kg quando a unidade for grama (R3, P1). Motivo: o valor por grama fica em unidade muito pequena para ler.
3. A regra de detalhe é por tipo de insumo, não por categoria (R4).

## 8. Ajustes em outras specs

- UI 10 entrega o componente de tip usado nos itens 6.1 e 6.3. Esta spec só consome o componente.

## 9. Critérios de aceite

- [ ] Filtro de nível de estoque aparece antes do filtro de status.
- [ ] Com o tipo semi-preparado, a categoria mostra só "Semi-preparados".
- [ ] Custo médio de um semi-preparado aparece com 2 casas.
- [ ] Insumo em grama mostra custo por kg; em litro e unidade, na própria unidade.
- [ ] Semi-preparado no detalhe mostra "Custo teórico da ficha" e não mostra "Última compra".
- [ ] Insumo bruto mostra "Última compra" e não mostra custo teórico.
- [ ] `MovementCostSection` mostra 2 casas e continua enviando o mesmo valor ao backend.
- [ ] Testes listados em §10 passam; `vue-tsc` e lint limpos ao fim da rodada.
- [ ] Verificação no navegador (skill `verify`) com um semi-preparado e um insumo bruto.

## 10. Casos de teste

`InventoryItemsTable.spec.ts`
1. Filtros: nível de estoque aparece antes de status.
2. Tipo semi-preparado: categorias = ["Semi-preparados"].
3. Troca de tipo para semi-preparado limpa categoria incompatível.

`formatUnitCost` (`utils.spec.ts`)
4. `"12.3456"` em `l` → `"R$ 12,35/l"`.
5. `"0.0123"` em `g` → `"R$ 12,30/kg"`.
6. `"1.5"` em `un` → `"R$ 1,50/un"`.

`ItemDetailView.spec.ts`
7. Semi-preparado: "Custo teórico da ficha" visível, "Última compra" ausente.
8. Bruto: "Última compra" visível, custo teórico ausente.

`MovementCostSection.spec.ts`
9. Custo unitário digitado é exibido com 2 casas; o payload enviado mantém a precisão.

**Testes existentes a revisar:** snapshots e asserts de `formatUnitCost` e de `toFixed(4)` em `movements` (grep antes de alterar).
