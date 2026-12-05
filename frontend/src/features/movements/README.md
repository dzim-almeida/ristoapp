# `frontend/src/features/movements/` — Movimentações de estoque

> Lista, resumo, Entrada e estorno de movimentações do livro-razão, a aba das perdas declaradas e as "Minhas movimentações" do cozinheiro.

## Propósito

Frontend do motor de movimentações (`transactions`), cujo backend vive no módulo `inventory`. Lançar a Entrada (só ela é manual, com a data do recebimento; Inventory 29), ver as linhas da contagem, da etiqueta e da produção, estornar a Entrada com senha do admin, e declarar, corrigir e cancelar perdas na aba "Perdas declaradas" (Transactions 20). O cozinheiro tem a tela própria "Minhas movimentações" (`/minhas-movimentacoes`): o que registrou nos últimos 7 dias, por dia, com "Ler etiqueta", "Devolver" e as perdas (Inventory 34). No aparelho compartilhado (Operational 10), a Movimentações mostra as últimas 12 horas de todos os cozinheiros, e a perda pede o PIN de quem declara, corrige ou cancela.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `route.ts` | `movementsRoutes` (Movimentações para admin e estoquista; Minhas movimentações para o cozinheiro) e `movementsDeviceRoutes` (Movimentações do aparelho) |
| `device/` | O aparelho (Operational 10): `service.ts` (`deviceMovementsService`: `kitchen-movements`, itens e perdas com PIN), `DeviceDeclaredLossDialog`, `DeviceDeclaredLossHost` e `DeviceMovementsView` |
| `views/` | `MovementsView` e `MyMovementsView` |
| `components/` | Aba Movimentações: tabela, filtros, cartões, gaveta "Nova Entrada" e de detalhe, campos de quantidade e custo, selo de tipo, menu e estorno. Aba Perdas declaradas: `DeclaredLossesTab`, `DeclaredLossesTable`, `DeclaredLossesSummaryCards`, `DeclaredLossesFilters`, `DeclaredLossActionsMenu`, `DeclaredLossDrawer`, `DeclaredLossDialog` (declarar e corrigir), `DeclaredLossFields` (os campos, também do diálogo do aparelho) e `CancelLossDialog`. Nas duas abas: `PanelPeriodNotice` (o selo "Período do painel", Transactions 21). Minhas movimentações: `MyMovementsTable` (grupos por dia; no aparelho, coluna "Quem" e sem grupos), `MyMovementBadge` e `MyMovementActionsMenu`. Host da ponte de `shared/composables`, montado no `App.vue`: `DeclaredLossHost`. |
| `composables/` | `useMovements`, `useMovementsSummary`, `useMovementsFilters`, `useCreateMovement`, `useMovementForm`, `useReverseMovement`, `useItemSearch`, `useMovementPreset` (recusa os atalhos antigos `?novo=saida` e `?novo=ajuste`), `useDeclaredLosses`, `useDeclaredLossesFilters`, `useLossItemSearch`, `useMyMovements`... |
| `service.ts` | `movementsService` (`/inventory/movements`) e `declaredLossesService` (`/stock-count/declared-losses` e `/inventory/declared-losses`); `listMyMovements` (`/inventory/my-movements`) |
| `schemas/` | Schemas zod de movimentação, filtros, formulário da Entrada e estorno; perda declarada, filtros e formulário da perda; linha de Minhas movimentações (`my-movement.schema.ts`) |
| `types.ts` | `MovementType`, `Movement`, `MovementsSummary`, `ItemOption`, `DeclaredLoss`, `LossesSummary`, `MyMovement`... |
| `constants.ts` | Tamanho de página, filtros, selos e tons por tipo, causas e situações das perdas, chaves de cache |
| `fixtures.ts` | Movimentações como a API responde, para testes e stories |
| `utils.ts` | Período, data, quantidade, valores com sinal, selo do tipo, textos das perdas e de Minhas movimentações (cabeçalho do dia, item, rascunho da perda) |

## Dependências

- Camadas, em uma direção só: `views → components/composables → store/service → schemas/types → shared/api` ([regras do frontend](../../../../.agent/rules/frontend-architecture.md)).
- Usa `shared/` (componentes `Base*`, cliente HTTP, utilitários).
- Da feature `auth`, só `store.ts` e `types.ts` (a sessão), como a regra 3 permite.
- Nenhuma outra feature importa esta. O `App.vue` (composição) monta o `DeclaredLossHost`; outras telas pedem o diálogo de perda pela ponte `shared/composables/useDeclaredLoss.ts`, sem import entre features. Minhas movimentações abre a leitura de etiqueta pela ponte `shared/composables/useLabelReading.ts` e leva aos lotes pelo nome da rota (`producao-lotes`; no aparelho, `dispositivo-producao-lotes`).

## Testes

Testes ao lado do código (`*.test.ts`). Rodar: `cd frontend && npx vitest run src/features/movements`.

## Docs e specs

- [`transactions/SUMMARY.md`](../../../../.agent/docs/transactions/SUMMARY.md): estado atual
- [`specs/transactions/`](../../../../.agent/specs/transactions/README.md): índice e ordem das specs
