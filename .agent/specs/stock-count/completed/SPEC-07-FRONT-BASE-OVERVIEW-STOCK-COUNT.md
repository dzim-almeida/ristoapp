# Stock-Count 07 — Base da feature e Visão Geral de Contagem

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-25) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Stock-Count 03](./SPEC-03-ROUTINES-SCHEDULE-STOCK-COUNT.md) e [Stock-Count 04](./SPEC-04-EXECUTION-LIFECYCLE-STOCK-COUNT.md) (backend), [Stock-Count 02](./SPEC-02-GROUPS-STOCK-COUNT.md) (`/groups/options`) |
| Bloqueia     | Stock-Count 08 a 12 |
| Referência   | [Acordo](../../../docs/stock-count/ACORDO.md) decisões 13, 15, 32 e 33; Figma "1 · Visão Geral — Rotinas" (`1076:2`), "2 · Visão Geral — Execuções" (`1079:2`), "9 · Estados — Visão Geral" (`1099:2`) e "13 · Anotações" (`1101:2`), fileKey `uQ1EIUdvEy6pG1Uu570cXb`, em [`figma/LINKS.md`](../../../docs/stock-count/archive/figma/LINKS.md); skill `design` |

> **Revisão (2026-12-21):** telas removidas na [Stock-Count 54](./SPEC-54-FRONT-OVERVIEW-NO-ROUTINES-STOCK-COUNT.md) — as abas da Visão Geral e o cartão "Programadas hoje" (a Visão Geral é só a lista de contagens, com três cartões).

> **Revisão (2026-12-21):** o cozinheiro passa a entrar no módulo: a mãe `contagem` aceita `cook`, `/contagem` o leva a "Minhas contagens" e as demais telas o devolvem a ela; isso revisa a decisão 13 do ACORDO, como a ADR-004 §2.4 registra ([Stock-Count 57](./SPEC-57-FRONT-COOK-COUNT-CARD-STOCK-COUNT.md)).

---

## 1. Objetivo

Trocar o placeholder `StockCountView` (hoje `ModuleUnderConstruction`, NAV-01 R1) pela **Visão Geral de Contagem** e criar a base que as telas 08 a 12 usam:

1. a **estrutura da feature** (`route.ts` com todos os nomes de rota, `constants.ts`, `types.ts`, `service.ts`, `utils.ts`, `fixtures.ts`, `schemas/`);
2. a tela **Visão Geral** em `/contagem`: quatro indicadores, abas **Rotinas** e **Execuções**, busca e filtros na URL, tabelas, rodapé, estados de carregando, vazio e erro;
3. a **regra de acesso** do módulo: admin e estoquista abrem; o cozinheiro não vê o item nem abre a URL; o que é só do admin (criar grupo e rotina, filtro de responsável) some para o estoquista.

## 2. Escopo

**Dentro do escopo**
- A feature como no §4; a Visão Geral e seus dois estados de aba; o menu de três pontos da linha da rotina; o `README.md` da feature.

**Fora do escopo**
- Grupos (Stock-Count 08), formulário e detalhe da rotina e contagem avulsa (09), progresso e medição (10), conferência (11), resultado (12): **cada uma acrescenta a própria rota** ao `route.ts`, porque registrar uma rota sem a view quebra o build; os nomes ficam todos em `constants.ts` desde já (Sales 10 D1).
- `GET /schedule` (nenhuma tela desta rodada o usa; o backend o mantém para a agenda futura) e o campo `overdue` do `OverviewOut` (o desenho não o mostra).

## 3. Inventário do Figma

Frames `1076:2` (aba Rotinas, admin, 1280 px) e `1079:2` (aba Execuções), lidos em 2026-11-25, no padrão da Visão Geral do Estoque (Inter).

| Elemento | Texto exato |
|----------|-------------|
| Linha do módulo (só nesta tela, em `text-primary`) | "Módulo de auditoria e estoque" |
| Título e subtítulo | "Visão Geral de Contagem" · "Organize rotinas, acompanhe as execuções e valide os resultados." |
| Botões do cabeçalho | "Gerenciar grupos" (secundário) · "Nova contagem" (secundário) · "Nova rotina" (primário) |
| Indicadores | "PROGRAMADAS HOJE" · "EM ANDAMENTO" · "AGUARDANDO VALIDAÇÃO" · "CONCLUÍDAS NO MÊS" (valores de exemplo 4 · 2 · 3 · 18) |
| Abas | "Rotinas" com o total · "Execuções" com o total |
| Busca e filtros, Rotinas | "Buscar por rotina, grupo ou insumo..." · selects "Todos os grupos", "Frequência", "Responsável", "Situação" |
| Colunas, Rotinas | ROTINA / INSUMOS · GRUPOS · FREQUÊNCIA · RESPONSÁVEL · SITUAÇÃO · OCORRÊNCIA · (menu) |
| Linha de rotina | Nome em destaque e, abaixo, "18 insumos"; grupos em texto ("Insumos Secos, Grãos"); frequência ("Semanal") com o dia e a hora abaixo ("Seg · 08:30"; "Diária" mostra só "07:30"; "Mensal" mostra "Último dia"; "Quinzenal" mostra "Sex · 07:00"); responsável com avatar e nome; selo de situação: "Programada", "Em andamento" (com o código "CT-0031" abaixo), "Aguardando validação" (com "CT-0029"), "Pausada"; ocorrência: "Hoje · 08:30", "Ter 18/11" com **"Atrasada · +2 não realizadas" em vermelho**, "Seg 24/11", "—" |
| Rodapé, Rotinas | "Exibindo 1 a 5 de 5 rotinas" |
| Busca e filtros, Execuções | "Buscar por código, rotina, grupo ou insumo..." · selects "Origem", "Responsável", "Situação", "Período" |
| Colunas, Execuções | CÓDIGO · EXECUÇÃO / ORIGEM · RESPONSÁVEL · SITUAÇÃO · DATA |
| Linha de execução | Código em mono ("CT-0031") · nome da rotina ou "Contagem avulsa" ou "Contagem corretiva", e abaixo "15 insumos · 6 de 15 insumos" e os avisos "Contagem aberta" (só se a modalidade é aberta), "1 item movimentado", "Corrige CT-0025", "Corrigida por CT-0032", "2 categorias" (escopo avulso), "Dia cancelado"; responsável; selo "Em andamento", "Rascunho", "Aguardando validação", "Concluída", "Cancelada" com a linha de estágio abaixo ("Iniciada", "Criada", "Enviada", "Concluída"); data ("Hoje · 07:32", "Seg 24/11", "Seg 17/11") |
| Rodapé, Execuções | "Exibindo 1 a 6 de 24 execuções" e "Página 1 de 4" |
| Estados (frame 9) | Carregando: esqueleto dos indicadores e da tabela, busca e filtros desabilitados, sem spinner de tela cheia. Vazio, nenhuma rotina: "Nenhuma rotina cadastrada" · "Crie a primeira rotina para programar as contagens de estoque do restaurante." com "Nova contagem" e "Nova rotina" (o estoquista vê só o texto). Vazio filtrado: "Nenhuma rotina encontrada" (em Execuções, "execuções") · "Nenhum resultado para os filtros aplicados. Ajuste a busca ou limpe os filtros." · "Limpar filtros". Erro: "Não foi possível carregar as rotinas" (ou "execuções") · "Verifique sua conexão e tente novamente. Se o problema continuar, avise o administrador." · "Tentar novamente" |
| Papéis (frame 13) | Admin: tudo. Estoquista: sem "Gerenciar grupos" e sem "Nova rotina"; mantém "Nova contagem"; vê as listas em leitura e age só nas contagens de que é responsável. Cozinheiro: sem acesso. Tablet: indicadores 2×2, busca numa linha e filtros embaixo, tabela sem Grupos, Frequência e Responsável. Celular: indicadores 2×2 compactos, abas rolam na horizontal, cada linha vira cartão, filtros abrem num painel "Filtros" |

**Sobras e divergências do desenho (registradas):**
(a) o menu de três pontos da linha da rotina não está aberto em nenhum frame: esta spec define o conteúdo (§9.4), aprovado pelo usuário em 2026-11-25;
(b) o frame mostra "Exibindo 1 a 6 de 24" e 4 páginas, ou seja, 6 por página; a lista usa **20 por página** como as outras (os dados do frame são exemplo);
(c) as opções dos selects "Origem", "Responsável", "Situação" e "Período" não estão abertas: §9.3 propõe os textos;
(d) o frame mostra o responsável das rotinas com avatar e nome; o filtro "Responsável" depende de `GET /responsibles`, que é **só do admin** (Stock-Count 03 revisão 1): o estoquista não vê esse select;
(e) o breadcrumb do desenho é "Início › Contagem"; está igual.

## 4. Estrutura de arquivos

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/stock-count/route.ts` | alterar | Mãe `contagem` com `children`; a Visão Geral; o guarda de admin (§5) |
| `frontend/src/features/stock-count/constants.ts` | criar | Nomes de rota, tamanho de página, chaves de cache, rótulos e tons (§9.1) |
| `frontend/src/features/stock-count/types.ts` | criar | Tipos dos dados (§7) |
| `frontend/src/features/stock-count/service.ts` | criar | `stockCountService`: leituras da Visão Geral (§8) |
| `frontend/src/features/stock-count/schemas/overview.schema.ts` | criar | Zod do `OverviewOut` |
| `frontend/src/features/stock-count/schemas/routine.schema.ts` | criar | Zod do `RoutineListOut` |
| `frontend/src/features/stock-count/schemas/execution.schema.ts` | criar | Zod do `ExecutionListOut` |
| `frontend/src/features/stock-count/schemas/filters.schema.ts` | criar | Filtros na URL (§8) |
| `frontend/src/features/stock-count/utils.ts` | criar | Datas, textos e destino de cada execução (§9.2) |
| `frontend/src/features/stock-count/fixtures.ts` | criar | Respostas de exemplo, nomes fictícios |
| `frontend/src/features/stock-count/composables/useOverview.ts` | criar | Indicadores |
| `frontend/src/features/stock-count/composables/useRoutines.ts` | criar | Lista de rotinas |
| `frontend/src/features/stock-count/composables/useExecutions.ts` | criar | Lista de execuções |
| `frontend/src/features/stock-count/composables/useOverviewFilters.ts` | criar | Filtros e aba ↔ URL |
| `frontend/src/features/stock-count/composables/useResponsibles.ts` | criar | Opções do filtro (só admin) |
| `frontend/src/features/stock-count/composables/useGroupOptions.ts` | criar | Opções do filtro "Todos os grupos" |
| `frontend/src/features/stock-count/components/OverviewStatCards.vue` | criar | Os quatro indicadores |
| `frontend/src/features/stock-count/components/RoutinesTable.vue` | criar | Tabela e estados da aba Rotinas |
| `frontend/src/features/stock-count/components/ExecutionsTable.vue` | criar | Tabela e estados da aba Execuções |
| `frontend/src/features/stock-count/components/RoutinesFilters.vue` | criar | Busca e filtros das rotinas |
| `frontend/src/features/stock-count/components/ExecutionsFilters.vue` | criar | Busca e filtros das execuções |
| `frontend/src/features/stock-count/components/RoutineRowMenu.vue` | criar | Menu de três pontos da linha |
| `frontend/src/features/stock-count/components/StatusBadge.vue` | criar | Selo de situação da rotina e da execução |
| `frontend/src/features/stock-count/views/StockCountView.vue` | alterar | A Visão Geral (substitui o placeholder) |
| `frontend/src/features/stock-count/views/StockCountView.stories.ts` | criar | Stories (caso 21) |
| `frontend/src/features/stock-count/README.md` | alterar | Reescrito: a feature deixa de ser placeholder (`AGENT.md` §5) |
| `.agent/CODEMAP.md` | alterar | Linha do `stock-count` com o frontend real |
| (testes) | criar | `route.test.ts`, `service.test.ts`, `schemas/*.test.ts`, `utils.test.ts`, os dos composables e componentes e `views/StockCountView.test.ts`: casos 01 a 22 |

Conferido no código (2026-11-25):
- O `router.ts` já inclui `...stockCountRoutes` no `appShellRoute` (`router.ts:67`); a rota atual é `{ path: 'contagem', name: 'contagem', meta: { title: 'Contagem', nav: { icon: ClipboardList, order: 40 } } }` **sem** `roles` (`features/stock-count/route.ts`): hoje o cozinheiro vê o item.
- O padrão de rota-mãe com filhas é o do `sales` (`features/sales/route.ts`): a mãe tem nome, `redirect` para a filha vazia, `meta.nav` e `roles`; as telas seguintes entram como filhas. O breadcrumb lê só `meta.title` **estático** dos registros casados (`shared/layout/MainLayout/useNavigation.ts:72-90`): não existe título dinâmico (por isso o `inventory` D1 não o tem).
- **O guard de papéis soma os papéis de todos os registros da rota** (`features/auth/route.ts:71-73`: `to.matched.flatMap(r => r.meta.roles ?? [])` e `hasRole(...roles)`), então uma filha com `roles: ['admin']` dentro de uma mãe `['admin','stockist']` **não** barra o estoquista. As rotas só do admin (Stock-Count 08 e 09) usam um `beforeEnter` próprio (§5), que a feature já pode usar (`features/auth/route.ts:32` e `:55` usam `beforeEnter`).
- Componentes: `BaseStatCard`, `BaseSegmentedControl` (escolha única, serve às abas), `BaseFilterBar` e `BaseTableFooter` (UI 15), `BaseTable`, `BaseBadge` (tons `neutral`, `brand`, `success`, `danger`, `amber`, `info`...), `BaseAvatar`, `BaseDropdownMenu`, `BaseEmptyState`, `BaseSkeleton`, `BaseSelect`, `BaseInput`, `BaseButton` (`shared/components/`). Tudo existe.
- O cliente HTTP é `shared/api/client.ts` e os envelopes `shared/api/envelope.ts` (`successEnvelope`, `paginatedEnvelope`); erros por `toApiError` (`shared/api/errors.ts`), decididos pelo `code` (`api-contract.md` §5.4).
- Os filtros de Movimentações e Vendas vivem na URL, em português (`useMovementsFilters`, `usePostingsFilters`): a mesma forma aqui.
- A sessão vem de `features/auth/store.ts` (`hasRole`), a única importação de outra feature que a regra 3 permite.

## 5. Rota e navegação

```ts
export const STOCK_COUNT_ROUTE_NAME = 'contagem'                        // /contagem (mãe; redireciona)
export const OVERVIEW_ROUTE_NAME = 'contagem-visao-geral'               // /contagem
export const GROUPS_ROUTE_NAME = 'contagem-grupos'                      // /contagem/grupos (Stock-Count 08)
export const GROUP_NEW_ROUTE_NAME = 'contagem-grupo-novo'               // /contagem/grupos/novo (08)
export const GROUP_EDIT_ROUTE_NAME = 'contagem-grupo-editar'            // /contagem/grupos/:groupId (08)
export const ROUTINE_NEW_ROUTE_NAME = 'contagem-rotina-nova'            // /contagem/rotinas/nova (09)
export const ROUTINE_ROUTE_NAME = 'contagem-rotina'                     // /contagem/rotinas/:routineId (09)
export const ROUTINE_EDIT_ROUTE_NAME = 'contagem-rotina-editar'         // /contagem/rotinas/:routineId/editar (09)
export const AD_HOC_ROUTE_NAME = 'contagem-avulsa'                      // /contagem/avulsa (09)
export const EXECUTION_ROUTE_NAME = 'contagem-execucao'                 // /contagem/execucoes/:executionId (10, progresso)
export const MEASURE_ROUTE_NAME = 'contagem-medicao'                    // /contagem/execucoes/:executionId/grupos/:groupId (10)
export const REVIEW_ROUTE_NAME = 'contagem-conferencia'                 // /contagem/execucoes/:executionId/conferencia (11)
export const RESULT_ROUTE_NAME = 'contagem-resultado'                   // /contagem/execucoes/:executionId/resultado (12)
```

`stockCountRoutes`: `{ path: 'contagem', name: STOCK_COUNT_ROUTE_NAME, redirect: { name: OVERVIEW_ROUTE_NAME }, meta: { title: 'Contagem', nav: { icon: ClipboardList, order: 40 }, roles: ['admin', 'stockist'] }, children: [{ path: '', name: OVERVIEW_ROUTE_NAME, component: () => import('./views/StockCountView.vue') }] }`. O cozinheiro sai do menu e vai a `forbidden` por URL.

**`requireAdmin`** (exportado de `route.ts`, usado pelas Stock-Count 08 e 09): `beforeEnter: () => useAuthStore().hasRole('admin') || { name: OVERVIEW_ROUTE_NAME }`. O estoquista que abre uma rota só do admin cai na Visão Geral, como o desenho manda ("a rota de escrita redireciona para a lista"). Os `meta.title` das filhas seguem a §11 D2: títulos estáticos.

## 6. Contrato consumido

`GET /stock-count/overview`, `GET /stock-count/routines`, `GET /stock-count/executions`, `GET /stock-count/groups/options`, `GET /stock-count/responsibles` (só admin). Sem escrita nesta spec.

| Código | Onde | Mensagem na tela |
|--------|------|------------------|
| `FORBIDDEN_ROLE` (403) | qualquer chamada | A rota já barra; se chegar, a tela de "sem permissão" do app |
| Falha de rede ou 5xx | indicadores, lista | O estado de erro do frame 9: título "Não foi possível carregar as rotinas" (ou "execuções"), "Verifique sua conexão e tente novamente. Se o problema continuar, avise o administrador." e "Tentar novamente" |

## 7. Schemas e tipos

Os schemas zod espelham, campo a campo (snake_case), `OverviewOut` (Stock-Count 03 §5), `RoutineListOut` (03, com a Revisão 1: `startable_date`, `can_start`, `last_changed_by_name`) e `ExecutionListOut` (04, com a Revisão 1: `origin`, `moved_count`, `day_cancelled`; e `accuracy`, Stock-Count 06). Decimais como texto (`decimalTextSchema` do padrão), datas `YYYY-MM-DD` como texto e instantes ISO com `offset`. `GroupOptionOut` (02) e `ResponsibleOut` (03) para os selects. `types.ts`: `Overview`, `RoutineListEntry`, `ExecutionListEntry`, `RoutineStatus`, `ExecutionStatus`, `Modality`, `Frequency`, `ExecutionOrigin`, `OverviewFilters`, `Role`.

## 8. Dados

`service.ts`: `getOverview()`, `listRoutines(query)`, `listExecutions(query)`, `listGroupOptions()`, `listResponsibles()`. Parâmetros das listas: `page`, `page_size` (20), e para as rotinas `search`, `group_id`, `frequency`, `responsible_id`, `status`; para as execuções `search`, `origin`, `responsible_id`, `status`, `date_from`, `date_to`.

Filtros e aba na URL, em português: `?aba=rotinas|execucoes` (padrão `rotinas`) · rotinas: `busca`, `grupo`, `frequencia` (`diaria`·`semanal`·`quinzenal`·`mensal`), `responsavel`, `situacao` (`programada`·`em-andamento`·`aguardando`·`pausada`), `pagina` · execuções: `busca`, `origem` (`rotina`·`avulsa`·`corretiva`), `responsavel`, `situacao` (`rascunho`·`em-andamento`·`aguardando`·`concluida`·`cancelada`), `periodo` (`hoje`·`semana`·`mes`·`30-dias`), `pagina`. Valor desconhecido cai no padrão (`.catch`). Trocar a aba **limpa** os filtros da outra. A situação "programada" da rotina e as outras do selo são **derivadas** (`status` e `open_execution`): para o filtro de situação das rotinas, `pausada` → `status=paused`, `em-andamento` e `aguardando` → rotinas ativas cuja `open_execution.status` bate (filtro aplicado no cliente sobre a página, D5), `programada` → ativas sem execução aberta.

Chaves de cache começam por `['stock-count', ...]`: `stockCountKeys.overview`, `.routines(query)`, `.executions(query)`, `.groupOptions`, `.responsibles`. Qualquer escrita das telas 08 a 12 invalida `['stock-count']`.

## 9. Componentes

1. **`constants.ts`:** nomes de rota do §5; `PAGE_SIZE = 20`; `FREQUENCY_LABELS` ("Diária", "Semanal", "Quinzenal", "Mensal"); `WEEKDAY_SHORT` (`['Dom','Seg','Ter','Qua','Qui','Sex','Sáb']`, ISO 1=Seg); **mapa de situação → tom do `BaseBadge`**: rotina "Programada" `neutral`, "Em andamento" `brand`, "Aguardando validação" `amber`, "Pausada" `neutral`; execução "Rascunho" `neutral`, "Em andamento" `brand`, "Aguardando validação" `amber`, "Concluída" `success`, "Cancelada" `danger`; opções de período e de origem (§9.3).
2. **`utils.ts`:** `formatDay(date)` ("Seg 24/11"; "Hoje" se for o dia local de hoje, no fuso `America/Sao_Paulo`), `formatTime("08:30:00")` → "08:30", `occurrenceText(routine)` (a linha da coluna Ocorrência: `startable_date` de hoje → "Hoje · 08:30"; `overdue_date` → "Ter 18/11" e, abaixo, em vermelho, "Atrasada" + " · +N não realizadas" quando `not_performed_count > 0`; senão `next_date` → "Seg 24/11"; pausada → "—"), `scheduleText(routine)` (a segunda linha da frequência), `routineStatus(routine)` (`paused` | `programada` | `in_progress` | `awaiting_validation`), `executionOriginText(execution)` (o nome da rotina, "Contagem avulsa" ou "Contagem corretiva"), `executionNotes(execution)` (a lista de avisos da segunda linha, na ordem do frame), `executionDestination(execution, role)` (a rota da §9.5) e `executionStage(execution)` (a linha "Iniciada", "Criada", "Enviada", "Concluída").
3. **Filtros:** "Todos os grupos" (+ `GET /groups/options`); "Frequência" (as quatro); "Responsável" (+ `GET /responsibles`, só admin; sem o select para o estoquista); "Situação" (as de cada aba, §8); "Origem" (Todas · Rotina · Avulsa · Corretiva); "Período" (Todo o período · Hoje · Esta semana · Este mês · Últimos 30 dias). Os textos dos selects são propostos (D6).
4. **`RoutineRowMenu.vue`** (só admin; `BaseDropdownMenu`, botão de três pontos sem borda, "Ações da rotina"): "Ver detalhes" (leva ao detalhe), "Editar rotina" (leva ao formulário; ambas rotas entram nas Stock-Count 09; até lá o item some, como a linha, por `router.hasRoute`), "Pausar rotina" ou "Retomar rotina" (`PATCH /routines/{id}/status`, feito pela Stock-Count 09: aqui o item só aparece se a Stock-Count 09 estiver registrada). O estoquista não vê a coluna do menu.
5. **`RoutinesTable.vue`:** `BaseTable` no padrão do estoque; a linha inteira abre `ROUTINE_ROUTE_NAME` (só se a rota existir, D4); selo por `StatusBadge`; avatar com as iniciais do responsável; vazio, filtrado e erro como o frame 9; o contador "Exibindo X a Y de N rotinas" no `BaseTableFooter`. **`ExecutionsTable.vue`:** a linha abre `executionDestination` (§9.2); cancelada de dia ("Dia cancelado") não abre nada (não tem o que ver); rodapé "Exibindo X a Y de N execuções".
6. **`OverviewStatCards.vue`:** quatro `BaseStatCard` (ícones `CalendarClock`, `Play`, `ClipboardCheck`, `CircleCheck` de `@lucide/vue`; tons `brand`, `amber`, `violet`, `success`), esqueleto enquanto carrega; "—" no cartão se o indicador falhou.
7. **Abas:** `BaseSegmentedControl` com "Rotinas" e "Execuções" mais o total de cada uma (`meta.total_items` de duas consultas de uma linha, `page_size=1`, para os dois totais aparecerem sempre).
8. **`StockCountView.vue`:** cabeçalho (a linha do módulo em `text-primary`, ícone `ClipboardList`), botões por papel (admin: "Gerenciar grupos" → `GROUPS_ROUTE_NAME`, "Nova contagem" → `AD_HOC_ROUTE_NAME`, "Nova rotina" → `ROUTINE_NEW_ROUTE_NAME`; estoquista: só "Nova contagem"; cada botão só aparece se a rota existir), os cartões, as abas e a tabela da aba.

## 10. Ações e erros

Trocar filtro ou aba volta à página 1. Erro da lista mostra o estado de erro com "Tentar novamente" (refaz a consulta); erro dos cartões deixa o "—" e não esconde a tabela. O cozinheiro nunca chega aqui (o guard o leva a `forbidden`). Nenhuma escrita nesta spec.

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | As rotas seguintes entram como filhas de `contagem` pelas specs delas; os nomes ficam todos em `constants.ts` | Registrar uma rota sem a view quebra o build (Sales 10 D1) |
| D2 | **Títulos de rota estáticos**: "Grupos de Insumos", "Criar Grupo", "Editar Grupo", "Nova Rotina", "Rotina", "Editar Rotina", "Contagem Avulsa", "Progresso", "Medição", "Conferência", "Resultado" | O breadcrumb lê só `meta.title` (`useNavigation.ts`). O desenho mostra o nome do grupo e o código `CT-0031` no breadcrumb; sem extensão do layout compartilhado isso não existe. O nome e o código ficam no cabeçalho da página. Confirmada pelo usuário em 2026-11-25 (a alternativa, uma spec da série UI de título dinâmico, fica para depois) |
| D3 | `requireAdmin` por `beforeEnter` | O guard soma papéis (conferido) e não barra uma filha só do admin dentro de uma mãe aberta ao estoquista |
| D4 | Linha e botão só viram link se a rota existir (`router.hasRoute`) | `RouterLink` com nome inexistente lança erro; as telas entram em specs separadas (Transactions 17 D2) |
| D5 | O filtro de situação das rotinas "em andamento" e "aguardando" age no cliente sobre a página | A API filtra `status` ativa/pausada, não a situação da execução aberta; criar o filtro no servidor aumentaria a Stock-Count 03 sem ganho para o volume (poucas dezenas de rotinas) |
| D6 | Opções dos selects de origem, período e situação são propostas | O frame não abre os selects |
| D7 | 20 linhas por página, as abas mostram o total das duas listas | Padrão das outras telas; o desenho já mostra o total ao lado do nome da aba |
| D8 | O estoquista não vê o filtro "Responsável" | `GET /responsibles` é só do admin (Stock-Count 03 D9); pedir ao estoquista daria `403` |

## 12. Ajustes em outras specs e regras

- **NAV-01:** o item "Contagem" ganha `roles: ['admin','stockist']` (era aberto a todos); atualizar o teste que lista o menu do cozinheiro (`features/stock-count/route.test.ts` e `router.test.ts`: `grep -n "contagem" src/router.test.ts`).
- `AGENT.md` §1, `CODEMAP.md` e README de código: linha do `stock-count` no frontend (ao concluir a série).
- **Testes existentes que mudam:** o teste do placeholder (`ModuleUnderConstruction`) sai.
- Acordo, decisão 13 e Figma 13: o estoquista "vê as listas em leitura e age só nas contagens de que é responsável": a tela só mostra "Iniciar" e "Continuar" quando `can_start` é verdadeiro (Stock-Count 09).

## 13. Critérios de aceite

- [x] "Contagem" aparece no menu para admin e estoquista, e some para o cozinheiro, que recebe "sem permissão" pela URL.
- [x] A Visão Geral mostra os quatro indicadores, as duas abas com o total, busca e filtros na URL, tabelas e rodapé com os textos do §3.
- [x] A rotina atrasada mantém o selo "Programada" e mostra "Atrasada · +N não realizadas" em vermelho na coluna Ocorrência.
- [x] O estoquista não vê "Gerenciar grupos", "Nova rotina", o filtro de responsável nem o menu da linha.
- [x] Carregando, vazio, vazio filtrado e erro iguais ao frame 9, nas duas abas.
- [x] `vue-tsc`, lint e `npm run test` inteiros verdes; `axe` sem violações nas stories; verificação visual (skill `design`) em 1440, 768 e 390 px.

## 14. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `route.test.ts` | Meta da mãe | `roles ['admin','stockist']`, `nav.order` 40, `title` "Contagem", redireciona à Visão Geral |
| 02 | `route.test.ts` | `requireAdmin` com admin e com estoquista | Passa; redireciona à Visão Geral |
| 03 | `schemas/*.test.ts` | Respostas das fixtures; campo faltando | Passam; a faltando é rejeitada |
| 04 | `schemas/filters.schema.test.ts` | `?aba=execucoes&origem=corretiva&situacao=concluida&periodo=mes&pagina=2`; valores inválidos | Lidos; inválidos caem no padrão; ida e volta |
| 05 | `utils.test.ts` | `formatDay` para hoje, amanhã e uma data passada; `formatTime` | "Hoje", "Ter 25/11", "Seg 17/11"; "08:30" |
| 06 | `utils.test.ts` | `occurrenceText`: hoje; atrasada com 2 não realizadas; atrasada sem outras; só próxima; pausada | "Hoje · 08:30"; "Ter 18/11" + "Atrasada · +2 não realizadas"; "Atrasada"; "Seg 24/11"; "—" |
| 07 | `utils.test.ts` | `routineStatus` e `executionNotes` | Os quatro estados da rotina; os avisos na ordem "Contagem aberta", "N itens movimentados", "Corrige CT-N" e "Corrigida por CT-N" |
| 08 | `utils.test.ts` | `executionDestination` por situação e papel | `draft`/`in_progress`/`cancelled` → progresso; `awaiting_validation` → conferência (admin) ou resultado (estoquista); `completed` → resultado; dia cancelado → `null` |
| 09 | `service.test.ts` | `listRoutines` e `listExecutions` com filtros | Parâmetros `search`, `group_id`, `frequency`, `responsible_id`, `origin`, `status`, `date_from`, `date_to`, `page`, `page_size=20` |
| 10 | `components/StatusBadge.test.ts` | Cada situação | Rótulo e tom do §9.1 |
| 11 | `components/RoutinesTable.test.ts` | Linhas das fixtures | Nome, insumos, grupos, frequência, responsável, selo e ocorrência; atrasada em vermelho |
| 12 | `components/RoutinesTable.test.ts` | Vazio, vazio filtrado, erro | Os três textos e botões do frame 9 |
| 13 | `components/ExecutionsTable.test.ts` | Linhas: rotina em andamento, avulsa rascunho, corrigida, corretiva, dia cancelado | Textos e avisos do §3; o dia cancelado não abre |
| 14 | `components/OverviewStatCards.test.ts` | Dados e falha | Quatro cartões; "—" no que falhou |
| 15 | `components/RoutineRowMenu.test.ts` | Admin; estoquista | O menu só para o admin; itens do §9.4 |
| 16 | `composables/useOverviewFilters.test.ts` | Trocar a aba | Filtros da outra aba limpos; página 1 |
| 17 | `views/StockCountView.test.ts` | Admin | Três botões; indicadores; aba Rotinas |
| 18 | `views/StockCountView.test.ts` | Estoquista | Só "Nova contagem"; sem filtro de responsável; sem menu da linha |
| 19 | `views/StockCountView.test.ts` | Rotas filhas **sem** estarem registradas | Botões e linhas renderizam sem link e sem erro |
| 20 | `views/StockCountView.test.ts` | Trocar situação e limpar filtros | Chamadas com os parâmetros; URL atualizada; página 1 |
| 21 | `views/StockCountView.stories.ts` | "Rotinas", "Execuções", "Vazio", "Erro", "Estoquista" | `axe` sem violações |
| 22 | `router.test.ts` | Menu do cozinheiro | Não contém "Contagem"; `/contagem` leva a `forbidden` |

> **Revisão 1 (2026-11-25), na implementação:**
> - **Contrato real (backend mergeado, SC 02 a 04):** `ExecutionListOut` ainda não tem `accuracy` (vem com a Stock-Count 06) nem a contagem de categorias do escopo: o aviso "2 categorias" do frame não aparece (o escopo avulso mostra só os insumos). `default_responsible` da rotina é `{id, name}`, sem papel.
> - **Calendário:** os exemplos do §3 e do caso 05 tratam 24/11/2026 como segunda; no calendário real é **terça**. Os testes usam o calendário real ("Qua 25/11", "Ter 17/11", "Qua 18/11").
> - **Textos derivados (decididos aqui):** Ocorrência no singular "+1 não realizada"; frequência mensal "Último dia" (dia 31) ou "Dia N"; quinzenal mostra o dia da semana da próxima ocorrência (a lista não traz a âncora); estágio "Dia cancelado" para o dia cancelado, que mostra a data da ocorrência; em andamento mostra "6 de 15 insumos" sob o selo (frame 2); vazio de Execuções sem filtro, não desenhado: "Nenhuma execução ainda" · "As contagens iniciadas pelas rotinas ou criadas como avulsas aparecem aqui.".
> - **D5 na prática:** com a situação "Programada", "Em andamento" ou "Aguardando validação", a tela pede uma página de até 100 rotinas ativas (máximo da API) e mostra as que batem, numa página só.
> - **Linha como link:** o projeto não tem clique em `<tr>`; o nome da rotina e o código da execução são o link (acessível pelo teclado), como em Vendas e Movimentações.
> - **Aparência, padrões do sistema sobre o frame (reforço do orquestrador):** tons dos selos e dos indicadores pela §9.1 e §9.6 (o frame usa azul, âmbar e violeta noutra ordem); responsável com avatar (§9.5); no celular os indicadores ficam um por linha (em 2×2 os rótulos cortavam), a tabela rola de lado com a primeira coluna fixa e os filtros empilham no `BaseFilterBar` (o frame 13 descreve cartões e um painel "Filtros"). No tablet, 2×2 e sem Grupos, Frequência e Responsável, como o frame 13. A 960 px de conteúdo o rótulo "Aguardando validação" do indicador termina em reticências (o `BaseStatCard` corta o rótulo).
> - **Fora da lista:** `composables/useTabTotals.ts` (os totais das abas, D7), `test-utils.ts` (sessão por papel e rotas das telas seguintes, usados nos testes e nas stories), `schemas/common.schema.ts` (peças comuns dos schemas) e `components/RoutinesFilters.vue`/`ExecutionsFilters.vue` já listados; `src/router.test.ts` ganhou o caso 22.
> - **Verificação:** 66 testes da feature e o caso 22; axe sem violações nas 5 stories; Storybook no Chromium a 960 px de conteúdo (a largura do frame de 1280 menos a barra lateral), 768 e 390 px, sem rolagem horizontal da página. Comparação com `1076:2` e `1079:2` por `get_screenshot`.

> **Revisão 2 (2026-11-26), Stock-Count 09 §12:** o menu da linha da rotina (`RoutineRowMenu`) ganhou "Cancelar o dia" (só com `startable_date` e sem execução aberta), e "Pausar rotina"/"Retomar rotina" passam a chamar `PATCH /routines/{id}/status`; a Visão Geral mostra "Rotina pausada.", "Rotina retomada." e "Dia cancelado." no topo.

> **Revisão 3 (2026-11-26), correções do usuário ([Stock-Count 14](./SPEC-14-FRONT-CORRECTIONS-STOCK-COUNT.md), item 5):** a aba "Execuções" passa a "Contagens" e vem **antes** de "Rotinas"; é a aba padrão (`/contagem` sem `aba`). A URL escreve `aba=rotinas` para a outra; `aba=execucoes` (links antigos) cai no padrão. Todos os textos de tela com "execução" viram "contagem" (coluna "Contagem / Origem", legenda, estados vazios, cabeçalho, rodapé). Rotas e identificadores continuam `execucoes`/`execution`. Design superado pela correção (divergência intencional com o frame "2 · Visão Geral").

> **Revisão 4 (2026-12-04), [Stock-Count 26](./SPEC-26-FRONT-ALL-ITEMS-ROUTINE-STOCK-COUNT.md):** a coluna "Grupos" da tabela de rotinas virou "O que conta", com o selo "Todos os insumos · {n}" ou "{g} grupos · {n} insumos" (os nomes no `title`); no celular, o mesmo selo fica no lugar da linha de insumos do cartão.

> **Revisão 5 (2026-12-07), revisão de frontend da série ADR-003 (decisões 168 a 178):** sem mudança de texto nem de rota nesta spec. A Revisão 9 do acordo lista as specs que mudam por essas decisões (16, 19, 20, 31 e 32), e a Visão Geral não está entre elas. Esta spec não cita o chip "Fecha o ciclo" (decisão 176, `closes_cycle`); se o frame da Visão Geral o mostrar, a mudança é da [Stock-Count 32](./SPEC-32-FRONT-CLOSING-CYCLES-STOCK-COUNT.md).
