# `frontend/src/features/movements/` — Movimentações de estoque

> Lista, resumo, Entrada e estorno de movimentações do livro-razão, e a aba das perdas declaradas.

## Propósito

Frontend do motor de movimentações (`transactions`), cujo backend vive no módulo `inventory`. Lançar a Entrada (só ela é manual, com a data do recebimento; Inventory 29), ver as linhas da contagem, da etiqueta e da produção, estornar a Entrada com senha do admin, e declarar, corrigir e cancelar perdas na aba "Perdas declaradas" (Transactions 20).

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `route.ts` | `movementsRoutes` |
| `views/` | `MovementsView` |
| `components/` | Aba Movimentações: tabela, filtros, cartões, gaveta "Nova Entrada" e de detalhe, campos de quantidade e custo, selo de tipo, menu e estorno. Aba Perdas declaradas: `DeclaredLossesTab`, `DeclaredLossesTable`, `DeclaredLossesSummaryCards`, `DeclaredLossesFilters`, `DeclaredLossActionsMenu`, `DeclaredLossDrawer`, `DeclaredLossDialog` (declarar e corrigir) e `CancelLossDialog`. Hosts das pontes de `shared/composables`, montados no `App.vue`: `DeclaredLossHost` e `StockAdjustmentHost` (hoje só mostra a recusa). `MovementTypeCards`, `MovementLotField` e `QrScanDialog` ficaram sem uso (Transactions 20 D5) |
| `composables/` | `useMovements`, `useMovementsSummary`, `useMovementsFilters`, `useCreateMovement`, `useMovementForm`, `useReverseMovement`, `useItemSearch`, `useMovementPreset` (recusa os atalhos antigos `?novo=saida` e `?novo=ajuste`), `useDeclaredLosses`, `useDeclaredLossesFilters`, `useLossItemSearch`... `useItemLots` ficou sem uso |
| `service.ts` | `movementsService` (`/inventory/movements`) e `declaredLossesService` (`/stock-count/declared-losses` e `/inventory/declared-losses`) |
| `schemas/` | Schemas zod de movimentação, filtros, formulário da Entrada e estorno; perda declarada, filtros e formulário da perda |
| `types.ts` | `MovementType`, `Movement`, `MovementsSummary`, `ItemOption`, `DeclaredLoss`, `LossesSummary`... |
| `constants.ts` | Tamanho de página, filtros, selos e tons por tipo, causas e situações das perdas, chaves de cache |
| `fixtures.ts` | Movimentações como a API responde, para testes e stories |
| `utils.ts` | Período, data, quantidade, valores com sinal, selo do tipo e textos das perdas |

## Dependências

- Camadas, em uma direção só: `views → components/composables → store/service → schemas/types → shared/api` ([regras do frontend](../../../../.agent/rules/frontend-architecture.md)).
- Usa `shared/` (componentes `Base*`, cliente HTTP, utilitários).
- Da feature `auth`, só `store.ts` e `types.ts` (a sessão), como a regra 3 permite.
- Nenhuma outra feature importa esta. O `App.vue` (composição) monta o `DeclaredLossHost` e o `StockAdjustmentHost`; outras telas pedem o diálogo de perda pela ponte `shared/composables/useDeclaredLoss.ts` e o ajuste por `useStockAdjustment.ts`, sem import entre features.

## Testes

Testes ao lado do código (`*.test.ts`). Rodar: `cd frontend && npx vitest run src/features/movements`.

## Docs e specs

- [`transactions/SUMMARY.md`](../../../../.agent/docs/transactions/SUMMARY.md): estado atual
- [`specs/transactions/`](../../../../.agent/specs/transactions/README.md): índice e ordem das specs
