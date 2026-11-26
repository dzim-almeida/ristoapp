# `frontend/src/features/stock-count/` — Contagens de estoque

> Visão Geral de Contagem (rotinas e execuções), grupos de insumos, rotinas (criar, editar e detalhes), contagem avulsa e a base das telas de medição, conferência e resultado.

## Propósito

Frontend do módulo `stock-count` (backend `stock_count`). A Stock-Count 07 criou a base da feature e a Visão Geral em `/contagem`; as telas seguintes (Stock-Count 08 a 12) entram como rotas filhas de `contagem`. Admin e estoquista abrem o módulo; o cozinheiro não. A Contagem observa e não escreve no livro-razão.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `route.ts` | `stockCountRoutes` (mãe `contagem` com a Visão Geral, os grupos, as rotinas e a avulsa) e `requireAdmin` (`beforeEnter` das telas só do admin) |
| `constants.ts` | Nomes de todas as rotas da série, tamanho de página, chaves de cache `['stock-count', ...]`, rótulos, tons e opções dos filtros |
| `types.ts` | Tipos inferidos dos schemas, os filtros da Visão Geral e os do histórico da rotina |
| `service.ts` | `stockCountService`: `/stock-count` (visão geral, rotinas e suas ocorrências, prévias, execuções, grupos) e a busca de insumos e categorias do `inventory`, validados pelo zod |
| `schemas/` | Zod das respostas (`overview`, `routine`, `routine-detail`, `execution`, `preview`, `group`, `item-option`, `common`), dos formulários (grupo, rotina, avulsa, cancelar o dia) e dos filtros na URL |
| `utils.ts` | Dia local (São Paulo), textos da ocorrência, da frequência, das execuções e do histórico, destino de cada execução, período em dias e a mensagem dos erros de ocorrência |
| `fixtures.ts` | Respostas de exemplo da API para testes e stories (nomes fictícios) |
| `store.ts` | `useRoutineDraftStore`: a memória do formulário da rotina enquanto "Criar novo grupo" roda, só em memória |
| `test-utils.ts` | Auxiliares de teste e de story: sessão por papel e um roteador com as rotas das telas seguintes |
| `composables/` | Visão Geral (`useOverview`, `useRoutines`, `useExecutions`, `useTabTotals`, `useOverviewFilters`, `useGroupOptions`, `useResponsibles`) grupos (`useGroups`, `useGroup`, `useGroupsFilters`, `useGroupForm`, `useSaveGroup`, `useSetGroupStatus`, `useItemPicker`, `useCategoryOptions`), rotinas (`useRoutine`, `useRoutineForm`, `useRoutinePreview`, `useSaveRoutine`, `useSetRoutineStatus`, `useStartOccurrence`, `useCancelDay`, `useRoutineHistory`, `useHistoryFilters`, `useExecution`) e avulsa (`useAdHocForm`, `useSelectionPreview`, `useCreateExecution`) |
| `components/` | Indicadores, tabelas e filtros da Visão Geral, menu da linha da rotina, selo de situação; tabela, filtros e menu dos grupos, campos do grupo, lista ordenada e diálogo de adicionar insumos; campos, frequência, grupos e diálogo de grupos da rotina, faixa e cartão do detalhe, histórico, diálogo "Cancelar o dia"; escopos, resumo e responsável da avulsa |
| `views/` | `StockCountView` (Visão Geral), `GroupsView` (lista de grupos), `GroupFormView` (criar e editar grupo), `RoutineFormView` (criar e editar rotina), `RoutineDetailView` (detalhe da rotina) e `AdHocView` (contagem avulsa) |

## Dependências

- Camadas, em uma direção só: `views → components/composables → service → schemas/types → shared/api` ([regras do frontend](../../../../.agent/rules/frontend-architecture.md)).
- Usa `shared/` (componentes `Base*`, cliente HTTP, envelopes).
- Da feature `auth`, só `store.ts` e `types.ts` (a sessão e o papel), como a regra 3 permite.
- Nenhuma outra feature importa esta. O atalho "Ajustar estoque" da Stock-Count 12 é um link de URL para `movements` (Transactions 19), sem importação.

## Testes

Testes ao lado do código (`*.test.ts`). Rodar: `cd frontend && npx vitest run src/features/stock-count`. O menu do cozinheiro e o `forbidden` estão em `src/router.test.ts`.

## Docs e specs

- [`docs/stock-count/`](../../../../.agent/docs/stock-count/README.md): acordo, Figma e aprendizados
- [`specs/stock-count/`](../../../../.agent/specs/stock-count/README.md): índice e roteiro da série
