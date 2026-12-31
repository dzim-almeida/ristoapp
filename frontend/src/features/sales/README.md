# `frontend/src/features/sales/` — Vendas e consumo esperado

> Histórico de lançamentos de vendas, ritmo, envio, pareamento, conferência, resultado e cancelamento. Desde a Sales 21 as vendas não baixam o estoque: gravam o consumo esperado pelas fichas, que a contagem compara com o real.

## Propósito

Telas do módulo `sales` (só admin, decisão 33): o administrador lança as vendas do caixa e o sistema grava o consumo esperado dos insumos pelas fichas técnicas, sem mexer no estoque (Sales 20 e 21). Cada spec de tela acrescenta a própria rota como filha de `/vendas`.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `route.ts` | `salesRoutes` (`/vendas`) |
| `views/` | `SalesView` (histórico), `NewPostingView` (envio e período), `PairingView` (pareamento), `ReviewView` (conferência) e `PostingDetailView` (resultado) |
| `components/` | Histórico (cartões, filtros, tabela, selo, lembrete, orientação, ritmo e o diálogo dos dias sem vendas), envio (etapas, arquivo, colunas, período, sobreposição, valor do registro manual, a pergunta do "Valor", valores e linhas não lidos), pareamento (cobertura, `ProductsTable` com as `ProductActions`, seletor, sugestão com a ficha inativa), conferência e resultado (cartões com o faturamento, produtos sem valor, avisos, períodos repetidos pendentes, `ConsumptionTable`: consumo esperado do insumo mais caro para o mais barato, com busca e tipo) e o diálogo de cancelar |
| `composables/` | Histórico (`usePostings`, `usePostingsFilters`, `useSalesStatus`, `useSalesSettings`...) , envio (`useImportFile`, `usePeriodCheck`, `usePostingDraftGuard`) pareamento (`usePairing`, `useProductOptions`), conferência e resultado (`usePostingPreview`, `useConfirmPosting`, `usePosting`, `useExpectedItems`) cancelamento (`useReversePosting`), dias sem vendas (`useClosedDays`) e vendas diferentes num período repetido (`useConfirmOverlap`) e faturamento confirmado depois (`useConfirmValue`) |
| `store.ts` | `usePostingDraftStore`: o lançamento em curso (arquivo, colunas, período), só na memória |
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
