# `frontend/src/features/sales/` — Vendas e consumo esperado

> Histórico de lançamentos de vendas, ritmo, o lançamento numa página só, resultado e cancelamento. Desde a Sales 21 as vendas não baixam o estoque: gravam o consumo esperado pelas fichas, que a contagem compara com o real.

## Propósito

Telas do módulo `sales` (só admin, decisão 33): o administrador lança as vendas do caixa e o sistema grava o consumo esperado dos insumos pelas fichas técnicas, sem mexer no estoque (Sales 20 e 21). Cada spec de tela acrescenta a própria rota como filha de `/vendas`.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `route.ts` | `salesRoutes` (`/vendas`) |
| `views/` | `SalesView` (histórico), `NewPostingView` (lançar vendas em uma página, `/vendas/novo`) e `PostingDetailView` (resultado) |
| `components/` | Histórico (dias faltantes, cartões, filtros, tabela e cartões do celular com o faturamento de cada um, selo, lembrete, orientação, frequência e o diálogo dos dias sem vendas); página de lançar (`PostingUploadCard` com o arquivo, o período e as colunas; `ColumnsForm`; `PostingNotices`; `PostingSummaryCards`; `ProductsTable` com as `ProductActions`, o seletor e a sugestão; `PairingBatchDialog`; `ConsumptionTable`; o registro manual e o faturamento dele; `PostingResult`, o resultado na própria página); detalhe (cartões, `SoldProductsTable` com os produtos vendidos, períodos repetidos pendentes) e o diálogo de cancelar |
| `composables/` | Histórico (`usePostings`, `usePostingsFilters`, `usePostingsSummary`, `useMissingDays`, `useSalesStatus`, `useSalesSettings`...); página de lançar (`useNewPosting`, que junta `useImportFile`, `usePairing`, `usePeriodSuggestion`, `usePeriodCheck`, `usePostingPreview` e `useConfirmPosting`), registro manual (`useManualLines`, `useProductOptions`), detalhe (`usePosting`, `useExpectedItems`), cancelamento (`useReversePosting`), dias sem vendas (`useClosedDays`), vendas diferentes (`useConfirmOverlap`) e faturamento confirmado depois (`useConfirmValue`) |
| `store.ts` | `usePostingDraftStore`: o lançamento em curso (os dois modos, período, arquivo recusado), só na memória |
| `service.ts` | `salesService`: chamadas de `/sales` e os parâmetros da lista |
| `schemas/` | Schemas zod das respostas e dos filtros na URL |
| `types.ts` | `PostingListEntry`, `PostingsSummary`, `SalesStatus`, `Rhythm`, filtros... |
| `constants.ts` | Nomes das rotas da série (`vendas-divergencias` só redireciona), chaves de cache, opções dos filtros e do ritmo |
| `fixtures.ts` | Respostas de exemplo da API, para testes e stories |
| `utils.ts` | Períodos, datas, percentuais e textos da linha |

## Dependências

- Camadas, em uma direção só: `views → components/composables → store/service → schemas/types → shared/api` ([regras do frontend](../../../../.agent/rules/frontend-architecture.md)).
- Usa `shared/` (componentes `Base*`, cliente HTTP, utilitários).
- Da feature `auth`, só `store.ts` e `types.ts` (a sessão), como a regra 3 permite.
- Nenhuma outra feature importa esta; Movimentações cita a rota do lançamento só pelo nome (`vendas-lancamento`).

## Testes

Testes ao lado do código (`*.test.ts`). Rodar: `cd frontend && npx vitest run src/features/sales`.

## Docs e specs

- [`docs/sales/`](../../../../.agent/docs/sales/README.md): acordo, ADRs e figma
- [`specs/sales/`](../../../../.agent/specs/sales/README.md): índice e ordem das specs
