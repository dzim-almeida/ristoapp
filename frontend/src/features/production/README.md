# `frontend/src/features/production/` — Produção: ordens, lotes e leituras de etiqueta

> Ordens de produção, lotes e validade, etiquetas e as leituras feitas na OP.

## Propósito

Abre a ordem com a prévia do que a ficha pede e dos lotes a usar primeiro (sem reservar nem conferir saldo), conclui (com o check "etiqueta lida" quando a ficha tem semi-preparado) ou cancela (com o aviso do que faltou no estoque), mostra rendimento e custo, gerencia lotes (QR, etiquetas, última leitura, perda pelo lote, descarte vencido com justificativa, estorno da leitura pelo admin). O cozinheiro do app só consulta; o aparelho veem porções, nunca o saldo em kg. Parte das ações roda também no aparelho compartilhado, com operador e PIN.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `route.ts` | `productionRoutes` e os nomes das rotas (ordens, nova ordem só para admin e estoquista, ordem, lotes, lote, QR do lote); `productionDeviceRoutes` (Produções e, como item próprio do menu do aparelho, Lotes e Validade) |
| `views/` | `ProductionView`, `NewProductionView`, `OrderDetailView`, `LotsView` e `LotDetailView` (com o modo QR, `?p=`) |
| `components/` | Ordens (tabela, filtros, cartões, cabeçalho, itens, rendimento, custo, diálogos de conclusão com o check e de cancelamento), lotes (tabelas, QR, etiquetas, perda pelo lote `LotLossDialog`, descarte vencido `LotDiscardDialog`, estorno da leitura `ReverseReadingDialog`) e passos do aparelho (`DeviceActionDialog`, `DeclaredOperatorDialog`; o `OperatorStep` está em `shared/components`), mais `lot-presentation.ts` e `order-status-presentation.ts` |
| `composables/` | `useOrders`, `useOrder`, `useCloseOrder`, `useLots`, `useLot`, `useLotLabels`, `useLotLabelUses` (com `useReverseReading`), `useLotLoss`, `useDiscardLot`, `useProductionApi`... (`useOperators` e `usePinErrors` estão em `shared/composables`) |
| `service.ts` | `productionService` e `createProductionService`: chamadas de `/production`, reaproveitadas pelo aparelho |
| `device/` | `service.ts`: o serviço pelo cliente do aparelho compartilhado |
| `schemas/` | Schemas zod de ordem, nova ordem, fechamento (com o check), formulários de perda, descarte e estorno (`lot-action-form.schema.ts`), lote (do gestor e do cozinheiro) e filtros |
| `types.ts` | `OrderStatus`, `CancelKind`, `ControlUnit`, `OrderListItem`, `OrdersFilters`... |
| `constants.ts` | Tamanhos de página, debounce e chaves de cache de ordens, lotes, leituras e avisos de validade |
| `fixtures.ts` | Ordens fictícias para testes e stories |
| `utils.ts` | Quantidade, período, tempo aberto e variação de rendimento |

## Dependências

- Camadas, em uma direção só: `views → components/composables → store/service → schemas/types → shared/api` ([regras do frontend](../../../../.agent/rules/frontend-architecture.md)).
- Usa `shared/` (componentes `Base*`, cliente HTTP, utilitários).
- Da feature `auth`, só `store.ts` e `types.ts` (a sessão), como a regra 3 permite.
- Nenhuma outra feature importa esta.

## Testes

Testes ao lado do código (`*.test.ts`). Rodar: `cd frontend && npx vitest run src/features/production`.

## Docs e specs

- [`production/SUMMARY.md`](../../../../.agent/docs/production/SUMMARY.md): estado atual
- [`specs/production/`](../../../../.agent/specs/production/README.md): índice e ordem das specs
