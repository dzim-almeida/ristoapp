# `frontend/src/features/production/` — Produção: ordens, lotes e separação

> Ordens de produção, lotes e validade, separação e etiquetas.

## Propósito

Abre a ordem com prévia de estoque, acompanha, conclui ou cancela, mostra rendimento e custo, gerencia lotes (QR, etiquetas, descarte, perda por validade) e a separação para a cozinha. Parte das ações roda também no aparelho compartilhado, com operador e PIN.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `route.ts` | `productionRoutes` e os nomes das rotas (ordens, nova ordem, ordem, lotes, lote, separação, QR do lote) |
| `views/` | `ProductionView`, `NewProductionView`, `OrderDetailView`, `LotsView`, `LotDetailView` e `SeparationView` |
| `components/` | Ordens (tabela, filtros, cartões, cabeçalho, itens, rendimento, custo, diálogos de conclusão e cancelamento), lotes (tabelas, QR, etiquetas, descarte, perda por validade), separação (por código, por QR, sem lote) e passos do aparelho (operador e PIN), mais `lot-presentation.ts` e `order-status-presentation.ts` |
| `composables/` | `useOrders`, `useOrder`, `useCloseOrder`, `useLots`, `useLot`, `useSeparate`, `useExpiredLoss`, `useLotLabels`, `useOperators`, `usePinErrors`... |
| `service.ts` | `productionService` e `createProductionService`: chamadas de `/production`, reaproveitadas pelo aparelho |
| `device/` | `service.ts`: o serviço pelo cliente do aparelho compartilhado |
| `schemas/` | Schemas zod de ordem, nova ordem, fechamento, lote, separação, operador e filtros |
| `types.ts` | `OrderStatus`, `CancelKind`, `ControlUnit`, `OrderListItem`, `OrdersFilters`... |
| `constants.ts` | Tamanhos de página, debounce e chaves de cache de ordens, lotes e separações |
| `fixtures.ts` | Ordens fictícias para testes e stories |
| `labels.ts` | Lote para etiquetas da impressão do navegador: funções puras (`lotLabels`, `labelQrValue`) |
| `utils.ts` | Quantidade, período, tempo aberto e variação de rendimento |

## Dependências

- Camadas, em uma direção só: `views → components/composables → store/service → schemas/types → shared/api` ([regras do frontend](../../../../.agent/rules/frontend-architecture.md)).
- Usa `shared/` (componentes `Base*`, cliente HTTP, utilitários).
- Da feature `auth`, só `store.ts` e `types.ts` (a sessão), como a regra 3 permite.
- Nenhuma outra feature importa esta.

## Testes

Testes ao lado do código (`*.test.ts`). Rodar: `cd frontend && npx vitest run src/features/production`.

## Docs e specs

- [`production/process/SUMMARY.md`](../../../../.agent/docs/production/process/SUMMARY.md): estado atual
- [`production/README.md`](../../../../.agent/specs/production/README.md): índice e ordem das specs
