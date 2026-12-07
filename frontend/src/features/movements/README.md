# `frontend/src/features/movements/` — Movimentações de estoque

> Lista, resumo e o "Nova movimentação" (Entrada, Saída, Perda e Ajuste) do livro-razão, e o estorno. A aba de perdas e "Minhas movimentações" saíram da tela da web (Transactions 21); no aparelho compartilhado, continuam.

## Propósito

Frontend do motor de movimentações (`transactions`), cujo backend vive no módulo `inventory`. Na tela da web, o botão "Nova movimentação" lança a Entrada (com a data do recebimento; Inventory 29), a Saída, a Perda e o Ajuste (Transactions 21); a lista mostra também as linhas da contagem, da etiqueta e da produção, e o estorno da Entrada pede a senha do admin. As perdas declaradas e a tela "Minhas movimentações" do cozinheiro não existem mais na web: o que sobra delas fica no aparelho compartilhado (Operational 10), que mostra as últimas 12 horas de todos os cozinheiros e pede o PIN de quem declara, corrige ou cancela uma perda.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `route.ts` | `movementsRoutes` (Movimentações para admin, estoquista e cozinheiro, com o botão só para admin e estoquista) e `movementsDeviceRoutes` (Movimentações do aparelho) |
| `device/` | O aparelho (Operational 10): `service.ts` (`deviceMovementsService`: `kitchen-movements`, itens e perdas com PIN), `DeviceDeclaredLossDialog`, `DeviceDeclaredLossHost` (a ponte de `shared/composables/useDeclaredLoss.ts`, montada no `App.vue`) e `DeviceMovementsView` |
| `views/` | `MovementsView` (a lista única, sem abas) |
| `components/` | Lista: `MovementsTable`, `MovementsFilters`, `MovementsSummaryCards`, `MovementDetailsDrawer`, `ReversalDialog`, `MovementActionsMenu`, `MovementTypeBadge`, `MovementReference`. Gaveta "Nova movimentação" (`MovementDrawer`, com os seletores de tipo e sentido, `MovementQuantityField`, `MovementCostSection` e `MovementItemSummary`). Perdas (no aparelho): `DeclaredLossFields` (os campos, também do diálogo do aparelho). Minhas movimentações (no aparelho): `MyMovementsTable` (no aparelho, coluna "Quem" e sem grupos), `MyMovementBadge` e `MyMovementActionsMenu`. |
| `composables/` | `useMovements`, `useMovementsSummary`, `useMovementsFilters`, `useCreateMovement` (também a recusa do lote de semi-preparado, `semiLots`), `useMovementForm`, `useMovementItem`, `useReverseMovement`, `useItemSearch` (busca por tipo de movimentação), `useCategoryOptions`, `useMovementPreset` (recusa os atalhos antigos `?novo=saida` e `?novo=ajuste`), `useDeclaredLosses` (o retorno da perda no aparelho) e `useLossItemSearch` |
| `service.ts` | `movementsService` (`/inventory/movements`, com a busca de itens por tipo) |
| `schemas/` | `movement-form.schema.ts` (formulário dos quatro tipos e `toCreateMovementPayload`), `movement.schema.ts`, `filters.schema.ts`, `reversal-form.schema.ts`; `declared-loss.schema.ts` e `loss-form.schema.ts` (perda, no aparelho); `my-movement.schema.ts` (Minhas movimentações, no aparelho) |
| `types.ts` | `MovementType`, `Movement`, `MovementsSummary`, `CreateMovementPayload` (união por tipo), `ItemOption`, `DeclaredLoss`, `MyMovement`... |
| `constants.ts` | Tamanho de página, filtros, selos e tons por tipo, causas e situações das perdas, chaves de cache |
| `fixtures.ts` | Movimentações como a API responde, para testes e stories |
| `utils.ts` | Período, data, quantidade, valores com sinal, selo do tipo, textos das perdas e de Minhas movimentações (cabeçalho do dia, item, rascunho da perda) |

## Dependências

- Camadas, em uma direção só: `views → components/composables → store/service → schemas/types → shared/api` ([regras do frontend](../../../../.agent/rules/frontend-architecture.md)).
- Usa `shared/` (componentes `Base*`, cliente HTTP, utilitários).
- Da feature `auth`, só `store.ts` e `types.ts` (a sessão), como a regra 3 permite.
- Nenhuma outra feature importa esta. O `App.vue` (composição) monta o `DeviceDeclaredLossHost`; outras telas pedem o diálogo de perda pela ponte `shared/composables/useDeclaredLoss.ts`, sem import entre features. A gaveta leva aos lotes pelo nome da rota (`producao-lotes`; no aparelho, `dispositivo-producao-lotes`).

## Testes

Testes ao lado do código (`*.test.ts`). Rodar: `cd frontend && npx vitest run src/features/movements`.

## Docs e specs

- [`transactions/SUMMARY.md`](../../../../.agent/docs/transactions/SUMMARY.md): estado atual
- [`specs/transactions/`](../../../../.agent/specs/transactions/README.md): índice e ordem das specs
