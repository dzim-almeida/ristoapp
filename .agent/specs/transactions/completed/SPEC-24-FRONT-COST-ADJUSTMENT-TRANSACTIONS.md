# Transactions 24 — Ajuste de custo no histórico de movimentações (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-22) |
| Camada       | Frontend (Vue) |
| Dependências | [Inventory 60](../../inventory/completed/SPEC-60-COST-ADJUSTMENT-INVENTORY.md) |
| Bloqueia     | — |
| Referência   | [Acordo da unidade e do custo](../../../docs/inventory/ACORDO-UNIDADE-E-CUSTO.md) decisões 3, 5 e 9; sem frame no Figma: segue a tabela e a gaveta atuais |

> **Revisão 2 (2026-12-23) — tipo novo ([Inventory 64](../../inventory/completed/SPEC-64-FRONT-UNIT-CHANGE-INVENTORY.md)):** `unit_change`, "Troca de unidade", com quantidade e valor com sinal, opção no filtro (`troca-unidade`) e sem estorno.

> **Revisão 1 (2026-12-22) — implementação:** (1) O caso 3 ficou em `schemas/filters.schema.test.ts`, onde a palavra da URL vira filtro da API (`readMovementsQuery`, `TYPE_FILTERS`, `toListParams`); o `useMovementsFilters` só repassa. (2) `schemas/filters.schema.ts` não mudou: as palavras aceitas saem de `TYPE_FILTERS`. (3) Arquivo de apoio fora da §3: `fixtures.ts` (`COST_ADJUSTMENT`). (4) A gaveta não mostra nota de "não estornável" para o ajuste: as notas existentes são por origem, e o ajuste não tem origem; o botão "Estornar" some pelo `is_reversible`. (5) Navegador: verificado ao fim da série.

---

## 1. Objetivo

O `GET /inventory/movements` passa a devolver o tipo `cost_adjustment`. Hoje o schema zod enumera os tipos, e um tipo desconhecido derruba a tela. Esta spec aceita o tipo, dá a ele um rótulo, um filtro e uma forma de mostrar a linha sem quantidade.

## 2. Escopo

**Dentro do escopo**
- `cost_adjustment` no schema, no selo do tipo, no filtro "Tipo" da tela e na URL.
- A linha na tabela e na gaveta de detalhes: sem quantidade, com o custo novo e a diferença com sinal.

**Fora do escopo**
- O diálogo do ajuste (Inventory 61) e o CMV (Stock-Count 43).

## 3. Arquivos afetados

Em `frontend/src/features/movements/`:

| Arquivo | Ação | O quê |
|---------|------|-------|
| `schemas/movement.schema.ts` | alterar | Tipo no `movementTypeSchema` |
| `types.ts` | alterar | `'ajuste-custo'` em `MovementTypeFilter` |
| `constants.ts` | alterar | `TYPE_FILTERS`, `TYPE_BADGES` e `TYPE_OPTIONS` |
| `utils.ts` | alterar | `typeBadge`; `isCostAdjustment`; `movementQuantityText`; `movementValueText` |
| `components/MovementsTable.vue` | alterar | Quantidade e valor da linha |
| `components/MovementDetailsDrawer.vue` | alterar | Quantidade, custo e valor |
| `schemas/filters.schema.ts` | alterar, se enumerar as palavras da URL | `ajuste-custo` |
| `*.test.ts` | alterar | Casos da §10 |

## 4. Contrato da API

Sem mudança no frontend além de ler o tipo (Inventory 60 §4): `quantity` e `stock_quantity` `"0.000"`, `unit_cost` com o custo novo por unidade de exibição, `total_value` com a diferença (com sinal), `is_reversible: false`. Filtro: `movement_type=cost_adjustment`.

## 5. Schemas

`movementTypeSchema` ganha `'cost_adjustment'`, com comentário. Nada mais muda no schema.

## 6. Especificação técnica

- **Selo:** "Ajuste de custo", tom `amber`.
- **Filtro:** opção "Ajuste de custo" (`ajuste-custo` na URL → `movement_type=cost_adjustment`), depois de "Estorno".
- **Tabela, coluna Quantidade:** "—" em `text-text-muted` (a linha não move estoque).
- **Tabela, coluna Valor:** a diferença com sinal (`-R$ 100,00`, `+R$ 55,00`), e embaixo "Novo custo R$ 40,00 / kg".
- **Gaveta:** Quantidade "—"; "Custo unitário" vira "Custo médio novo"; "Valor total" vira "Diferença no estoque", com sinal; "Saldo depois" segue igual. Sem "Estornar" (`is_reversible` falso).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Valor com sinal só no ajuste | Nas outras linhas a cor da quantidade já diz a direção; no ajuste não há quantidade |
| D2 | Tom âmbar, como o estorno | É uma correção, não uma entrada nem uma saída |

## 8. Ajustes em outras specs

Nenhum.

## 9. Critérios de aceite

- [x] A tela de movimentações abre com um ajuste de custo na página, sem erro de contrato.
- [x] O filtro "Ajuste de custo" pede `movement_type=cost_adjustment`.
- [x] Vitest, `vue-tsc -p tsconfig.app.json` e lint verdes.
- [ ] Verificado no navegador com a pilha local.

## 10. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 1 | `movement.schema.test.ts` | Linha `cost_adjustment` | Aceita |
| 2 | `utils.test.ts` | `typeBadge('cost_adjustment')`; textos de quantidade e valor | "Ajuste de custo"; "—"; "-R$ 100,00" e "+R$ 55,00" |
| 3 | `useMovementsFilters.test.ts` | `?tipo=ajuste-custo` | `movement_type=cost_adjustment` |
| 4 | `MovementsTable.test.ts` | Linha de ajuste | "—", "-R$ 100,00", "Novo custo R$ 40,00 / kg" |
| 5 | `MovementDetailsDrawer.test.ts` | Gaveta do ajuste | Rótulos da §6, sem "Estornar" |
