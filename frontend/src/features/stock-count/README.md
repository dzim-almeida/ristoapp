# `frontend/src/features/stock-count/` — Contagens de estoque

> Visão Geral de Contagem (rotinas e execuções), grupos de insumos, rotinas (criar, editar e detalhes), contagem avulsa, progresso e medição, conferência e validação, resultado, histórico e contagem corretiva.

## Propósito

Frontend do módulo `stock-count` (backend `stock_count`). A Stock-Count 07 criou a base da feature e a Visão Geral em `/contagem`; as telas seguintes (Stock-Count 08 a 12) entram como rotas filhas de `contagem`. Admin e estoquista abrem o módulo; o cozinheiro não. A Contagem observa e não escreve no livro-razão.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `route.ts` | `stockCountRoutes` (mãe `contagem` com a Visão Geral, os grupos, as rotinas, a avulsa, o progresso, a medição, a conferência e o resultado) e `requireAdmin` (`beforeEnter` das telas só do admin) |
| `constants.ts` | Nomes de todas as rotas da série, tamanho de página, chaves de cache `['stock-count', ...]`, rótulos, tons e opções dos filtros |
| `types.ts` | Tipos inferidos dos schemas, os filtros da Visão Geral, do histórico da rotina, dos itens da medição e do resultado |
| `service.ts` | `stockCountService`: `/stock-count` (visão geral, rotinas e suas ocorrências, prévias, execuções e suas ações, itens e medições, resultado, rodadas, lotes e validação, grupos) e o estado das vendas e a busca de insumos e categorias do `inventory`, validados pelo zod |
| `schemas/` | Zod das respostas (`overview`, `routine`, `routine-detail`, `execution`, `execution-detail`, `item`, `result`, `pendings`, `round`, `event`, `preview`, `group`, `item-option`, `report`, `cmv`, `common`), dos formulários (grupo, rotina, avulsa, cancelar o dia, medição, cancelar e atribuir, excluir, recontar, validar e estornar, contagem corretiva) e dos filtros na URL (com o período do CMV, `cmv-filters`) |
| `utils.ts` | Dia local (São Paulo), textos da ocorrência, da frequência, das execuções e do histórico, destino de cada execução, período em dias, a mensagem dos erros de ocorrência, o total da medição na unidade de exibição os selos de item e de grupo, os valores com sinal, a faixa da acuracidade (`accuracyBand`) e os textos dos eventos, com o corte e o estorno (Stock-Count 20), e os textos do relatório (classe, lacuna de vendas, percentual, Stock-Count 21) e do CMV por período (dia operacional, semana, quinzena, mês, selo do dia, Stock-Count 24) |
| `fixtures.ts` | Respostas de exemplo da API para testes e stories (nomes fictícios) |
| `store.ts` | `useRoutineDraftStore`: a memória do formulário da rotina enquanto "Criar novo grupo" roda, só em memória |
| `test-utils.ts` | Auxiliares de teste e de story: sessão por papel, um roteador com as rotas das telas seguintes e as larguras de celular e tablet das stories (`STORY_VIEWPORTS`, `onViewport`) |
| `test-screen.ts` | Só dos testes (importa o `vitest`): `mockScreenWidth(largura)`, um `matchMedia` falso para as telas de celular e tablet (Stock-Count 13) |
| `composables/` | Visão Geral (`useOverview`, `useRoutines`, `useExecutions`, `useTabTotals`, `useOverviewFilters`, `useGroupOptions`, `useResponsibles`) grupos (`useGroups`, `useGroup`, `useGroupsFilters`, `useGroupForm`, `useSaveGroup`, `useSetGroupStatus`, `useItemPicker`, `useCategoryOptions`), rotinas (`useRoutine`, `useRoutineForm`, `useRoutinePreview`, `useSaveRoutine`, `useSetRoutineStatus`, `useStartOccurrence`, `useCancelDay`, `useRoutineHistory`, `useHistoryFilters`, `useExecution`) avulsa (`useAdHocForm`, `useSelectionPreview`, `useCreateExecution`) e progresso e medição (`useExecutionItems`, `useMeasurementAutosave`, `useSaveTracker`, `useExecutionActions`, `useStartExecution`, `useSubmitExecution`, `useAssignExecution`, `useCancelExecution`), etiquetas (`useCountLabelReading`, `useItemLabels`, Stock-Count 19) e conferência (`useResult`, `useResultSummary`, `useExcludedItems`, `useItemLots`, `useRounds`, `useReviewState`, `usePendings`, `useExcludeItem`, `useRequestRecount`, `useValidateExecution`) e resultado (`useExecutionEvents`, `useCreateCorrection`, `useReverseExecution`, Stock-Count 20), relatório (`useReport`, Stock-Count 21), CMV por período (`usePeriodCmv`, Stock-Count 24) e a largura da tela (`useScreen`: `usePhone`, `useTablet`, Stock-Count 13) |
| `components/` | Indicadores, tabelas e filtros da Visão Geral, menu da linha da rotina, selo de situação; tabela, filtros e menu dos grupos, campos do grupo, lista ordenada e diálogo de adicionar insumos; campos, frequência, "O que contar" (`RoutineScopeSection`, todos os insumos ou grupos, Stock-Count 26), grupos e diálogo de grupos da rotina, faixa e cartão do detalhe, histórico, diálogo "Cancelar o dia"; escopos, resumo e responsável da avulsa; ficha, avisos, progresso, cartões de grupo, menu e diálogos da contagem, cartão do item, linha de medição e indicador de salvamento; leitura das etiquetas da contagem (`CountLabelReadingDialog`, `CountPotWeightPanel`), etiquetas do insumo (`ItemLabelsBlock`) e o envio com o corte (`SubmitDialog`, Stock-Count 19); resumo, tabela, filtros, alertas, lotes, excluídos, avisos, gavetas e diálogos da conferência, com os cartões do cabeçalho, as faixas e o rodapé (`ReviewHeaderCards`, `ReviewBanners`, `ReviewTableInsights`, Stock-Count 32 no modo da conferência), as pendências e os avisos (`PendingsDrawer`, com os cartões `PendingSurplusCard`, `PendingUnreadLabelCard` e `PendingUsedLabelCard`; `WarningsDrawer`; `FoundLabelDialog`, estorno da leitura D06c-3b; `UsedLabelJustifyDialog`, F04n; `IrregularPotDialog`, pote com peso irregular, sem frame, Stock-Count 32 Revisão 5; `ValidateDialog`, F05n-a/b/c; Stock-Count 19 e 32). `ResolveSurplusDialog` e `CauseSelect` ficaram sem uso (Stock-Count 32, Revisão 3: apagar é pergunta ao usuário); cabeçalho, aviso de corrigida, trilha, cartões do estoquista e diálogo da corretiva; o estorno da contagem (`ReverseCountDialog`, `ReversedNotice`) e as etiquetas do insumo no resultado (`ItemLabelsDrawer`, Stock-Count 20); o relatório e o CMV da semana (`WeekCmvCascade`, `ReportSummaryCards`, `ReportRawTable`, `ReportSemiTable`, `ReportReturnsTable`, `ReportBandBadge`, `ReportItemMenu`, Stock-Count 21); o CMV por período (`CmvPeriodPicker`, `CmvSummaryCards`, `CmvSealNotice`, `CmvDayChart`, `CmvDaysTable`, Stock-Count 24); a acuracidade com cor por faixa (`AccuracyValue`) e os cartões da modalidade (`ModalityCards`, Stock-Count 14); o painel "Filtros" do celular (`FiltersPanel`) e a gaveta do item da conferência no tablet (`ResultItemDrawer`) |
| `views/` | `StockCountView` (Visão Geral), `GroupsView` (lista de grupos), `GroupFormView` (criar e editar grupo), `RoutineFormView` (criar e editar rotina), `RoutineDetailView` (detalhe da rotina), `AdHocView` (contagem avulsa), `ExecutionProgressView` (progresso), `MeasureView` (medição), `ReviewView` (conferência), `ResultView` (resultado) `CountReportView` (relatório e CMV da semana, Stock-Count 21) e `PeriodCmvView` (CMV por período, Stock-Count 24) |

## Dependências

- Camadas, em uma direção só: `views → components/composables → service → schemas/types → shared/api` ([regras do frontend](../../../../.agent/rules/frontend-architecture.md)).
- Usa `shared/` (componentes `Base*`, cliente HTTP, envelopes).
- Da feature `auth`, só `store.ts` e `types.ts` (a sessão e o papel), como a regra 3 permite.
- Nenhuma outra feature importa esta. "Ver movimentações" do resultado leva à tela de movimentações pelo nome da rota; o atalho "Ajustar estoque" e a ponte `shared/composables/useStockAdjustment.ts` saíram na Stock-Count 20.

## Testes

Testes ao lado do código (`*.test.ts`). Rodar: `cd frontend && npx vitest run src/features/stock-count`. O menu do cozinheiro e o `forbidden` estão em `src/router.test.ts`.

## Docs e specs

- [`docs/stock-count/`](../../../../.agent/docs/stock-count/README.md): acordo, Figma e aprendizados
- [`specs/stock-count/`](../../../../.agent/specs/stock-count/README.md): índice e roteiro da série
