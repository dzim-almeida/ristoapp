# `frontend/src/features/movements/` — Movimentações de estoque

> Lista, resumo, lançamento e estorno de movimentações do livro-razão.

## Propósito

Frontend do motor de movimentações (`transactions`), cujo backend vive no módulo `inventory`. Lançar Entrada, Saída, Perda e Ajuste, com embalagem e lote (inclusive por leitura de QR), e estornar com senha do admin.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `route.ts` | `movementsRoutes` |
| `views/` | `MovementsView` |
| `components/` | Tabela, filtros e cartões de resumo, gaveta de lançamento e de detalhe, campos de quantidade, custo e lote, seletor de tipo, selo de tipo, menu de ações, diálogo de leitura de QR e o `StockAdjustmentHost` (a "Nova Movimentação" aberta por outra tela, pela ponte de `shared/composables`, Stock-Count 14) |
| `composables/` | `useMovements`, `useMovementsSummary`, `useMovementsFilters`, `useCreateMovement`, `useMovementForm`, `useReverseMovement`, `useItemSearch`, `useItemLots`, `useMovementPreset` (atalhos de URL `?novo=saida` e `?novo=ajuste` que abrem o painel preenchido)... |
| `service.ts` | `movementsService`: chamadas de `/inventory/movements` |
| `schemas/` | Schemas zod de movimentação, filtros, formulário e estorno |
| `types.ts` | `MovementType`, `Movement`, `MovementsSummary`, `ItemOption`... |
| `constants.ts` | Tamanho de página, rótulos e tons por tipo, chaves de cache |
| `fixtures.ts` | Movimentações como a API responde, para testes e stories |
| `utils.ts` | Período, data, quantidade e valores com sinal |

## Dependências

- Camadas, em uma direção só: `views → components/composables → store/service → schemas/types → shared/api` ([regras do frontend](../../../../.agent/rules/frontend-architecture.md)).
- Usa `shared/` (componentes `Base*`, cliente HTTP, utilitários).
- Da feature `auth`, só `store.ts` e `types.ts` (a sessão), como a regra 3 permite.
- Nenhuma outra feature importa esta. O `App.vue` (composição) monta o `StockAdjustmentHost`; o resultado da contagem pede o painel pela ponte `shared/composables/useStockAdjustment.ts`, sem import entre features.

## Testes

Testes ao lado do código (`*.test.ts`). Rodar: `cd frontend && npx vitest run src/features/movements`.

## Docs e specs

- [`transactions/SUMMARY.md`](../../../../.agent/docs/transactions/SUMMARY.md): estado atual
- [`specs/transactions/`](../../../../.agent/specs/transactions/README.md): índice e ordem das specs
