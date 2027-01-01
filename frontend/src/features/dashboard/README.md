# `frontend/src/features/dashboard/` — Painel

> Leitura das rotas `/dashboard`, período no endereço, formatos e cores do Painel. A página `/painel` e as listas "Ver todos" dentro dela.

## Propósito

Frontend do módulo `dashboard`, só de leitura e só do administrador. A Dashboard 07 criou a base (dados, período e formatos); as telas entraram nas specs 08 a 15. A tela não soma nem calcula: percentuais, totais e "Outros" vêm da API (Dashboard 07 D1). Dinheiro, quantidade e percentual são texto decimal; só a geometria dos gráficos usa `number`.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `route.ts` | `dashboardRoutes`, filhas do `MainLayout` (NAV-01): `painel` é a mãe, com o menu; `painel-visao-geral` é a primeira página, e `/painel/{insumos,pratos,precos,fornecedores}`, as listas |
| `constants.ts` | Chaves de cache `['dashboard', rota, período, ...filtros]`, cores por sentido (`CHART_COLORS`, `GROUP_COLORS`, `PATH_COLORS`, `LOSS_CAUSES`, `SUPPLIER_COLORS`, `HEALTH_COLORS`) os nomes das rotas de destino (`ROUTES`) e os limites das listas |
| `types.ts` | Tipos inferidos dos schemas, a escolha de período (`PeriodChoice`, nulo = padrão) e os filtros das listas |
| `service.ts` | `dashboardService`: uma função por rota, com a resposta validada pelo zod |
| `schemas/` | Zod das respostas (um arquivo por arquivo de `backend/src/modules/dashboard/schemas/`) o período na URL (`period-query`) e os filtros, a ordem e a página das listas na URL (`list-filters`) |
| `composables/` | `usePeriod` (período na URL), as consultas (`usePeriods`, `useCmv`, `useGroupItems`, `useDishChart`, `usePurchases`), as listas paginadas (`useItems`, `useDishes`, `usePrices`, `useSuppliers`, todas sobre `useListPage`), `useListFilters` (os filtros da lista na URL), `useReturnToBlock` (da lista de volta ao bloco dela na página) e `useRouteTarget` (destino, ou nada quando a rota não existe) |
| `charts/` | Contas dos gráficos, sem Vue: `treemap` (o mapa do estoque), `flow` (as faixas do CMV por caminho), `dishes-plot` (o lugar e o tamanho de cada prato), `ring` (as fatias do anel de fornecedores), `results-plot` (as linhas e as barras do resultado por ciclo) e `scale` (os passos redondos de um eixo) |
| `components/` | `lists/` (a moldura das listas, `ListPage`, a tabela de cada uma e as partes da linha), o cabeçalho, o período sem dado (`EmptyPeriod`), os quatro números (`SummaryNumbers`), os avisos (`PeriodAlerts`), o estoque contado (`StockBlock`, `StockMap`), o CMV por caminho (`PathBlock`, `PathFlow`), as perdas (`LossesBlock`), os grupos e insumos (`GroupsBlock`, `GroupRow`, `GroupSumRow`, `GroupItems`, `FlowBar` e as colunas em `group-grid.ts`), o gráfico de pratos (`DishesBlock`, `DishesChart`, `DishTip`, `SizeLegend`), o preço dos insumos (`PricesBlock`, `PriceRow`), os fornecedores (`SuppliersBlock`, `SupplierRing`), o resultado por ciclo (`ResultsBlock`, `ResultsLines`, `ResultsBars`, `ResultsTable` e o que os dois gráficos têm em comum, em `ResultsPlot`), a barra dividida (`ShareBar`), a hachura (`HatchPattern`), a área de toque dos links (`tap-area.ts`) e a moldura dos blocos (`SectionTitle`, `BlockCard`, `BlockTotal`, `BlockError`); `period/`: o campo do período (`PeriodField`), com a lista, a grade de meses e o passo "Personalizado" (Dashboard 08) |
| `utils/` | `format` (dinheiro em reais inteiros, percentual, datas), `period` (nome e datas do período), `alerts` (que aviso mostrar e o texto), `group` (cor e nome do grupo), `path` (as linhas do CMV por caminho), `flow-text` (a conta de um grupo ou insumo, em palavras), `dish` (o custo, as vendas e o destino de um prato), `prices` (com o que se compara e a mudança de um preço), `suppliers` (quem cobrou mais que outro), `results` (as colunas do gráfico, as linhas da tabela e por que falta o CMV %) e `custom-period` (intervalo entre duas contagens e quantos ciclos ele tem) |
| `test-support/` | Só de testes e stories: `fixtures.ts` (o novembro da especificação, gravado do backend), `test-utils.ts`, `test-list.ts` (abre uma lista com o service simulado) e `test-screen.ts` (largura da tela) |
| `views/` | `DashboardView.vue`: a página, com as seções de cada situação do período e o erro de cada rota; `{Items,Dishes,Prices,Suppliers}ListView.vue`: as listas. Os stories têm uma tela por frame do Figma |

## Dependências

- Camadas, em uma direção só: `views → components/composables → service → schemas/types → shared/api` ([regras do frontend](../../../../.agent/rules/frontend-architecture.md)).
- Usa só `shared/`. Nenhuma outra feature importa esta; os links para outras telas usam o nome da rota.

## Testes

Testes ao lado do código (`*.test.ts`). Rodar: `cd frontend && npx vitest run src/features/dashboard`.

## Docs e specs

- [`docs/dashboard/`](../../../../.agent/docs/dashboard/README.md): especificação, arquitetura e Figma
- [`specs/dashboard/`](../../../../.agent/specs/dashboard/README.md): índice e roteiro da série
