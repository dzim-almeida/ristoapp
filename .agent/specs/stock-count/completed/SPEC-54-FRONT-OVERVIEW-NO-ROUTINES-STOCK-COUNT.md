# Stock-Count 54 — Visão Geral sem rotinas, nome da contagem nas telas e saída das telas de rotina e de grupos de contagem

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-21) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Stock-Count 53](./SPEC-53-ARCHIVE-ROUTINES-REMOVE-COUNT-GROUPS-STOCK-COUNT.md) (rotas removidas, Visão Geral sem rotina, `/responsibles` com cozinheiros), [Stock-Count 49](./SPEC-49-NAME-CARD-RESPONSIBLE-ROUTINE-ARCHIVE-STOCK-COUNT.md) (`name` e `display_name` na execução) |
| Bloqueia     | Stock-Count 55 ("Nova Contagem"), 56, 57 e 58 |
| Referência   | [Acordo da remodelagem](../../../docs/stock-count/ACORDO-REMODELAGEM-CONTAGEM.md) decisões **184**, **185**, **188** (exibição), **201**, **202**, Pr3, D5; [ADR-004](../../../docs/stock-count/adr/ADR-004-REMODELAGEM-CONTAGEM.md) §2.1, §2.2 e §2.5; desenho do usuário de 2026-12-20 na Stock-Count 53 ("Arquivar rotina é tirar todas as funcionalidades dessa feature da tela"). **Sem frame:** design dispensado (decisão 203) |

> **Revisão 1 (2026-12-21) — rótulos dos papéis (escrita da Stock-Count 55):** com `cook` em `responsibleSchema` (§5), os cinco `ROLE_LABELS: Record<Responsible['role'], string>` que ficam (`CountSettingsFields.vue`, `LateCountDialog.vue`, `AssignDialog.vue`, `CorrectionDialog.vue`, `RecountBatchDialog.vue`) deixam de compilar (`vue-tsc`: falta a chave `cook`). Esta spec passa a criar em `constants.ts` `RESPONSIBLE_ROLE_LABELS: Record<Responsible['role'], string> = { admin: 'Administrador', stockist: 'Estoquista', cook: 'Cozinheiro' }`, e os cinco componentes importam dele no lugar da cópia local. Entram na §3.2 como "alterar". Sem caso de teste novo: o `vue-tsc` do critério de aceite cobre. As respostas do usuário na aprovação (2026-12-21): P1 e P2 como recomendado.

> **Revisão 2 (2026-12-21) — notas da implementação:** (1) na `ExecutionsTable` a primeira linha da coluna "Contagem" passou a ter `data-part="title"` (era `origin`), porque ela agora mostra o título e não a origem; a nota de origem tem `data-part="origin-note"` (§8.3). (2) As fixtures: `execution()` é agora uma contagem avulsa **com nome** (`scope: 'items'`, `origin: 'ad_hoc'`, sem rotina), e a contagem antiga de rotina é `oldRoutineExecution()` (`name: null`, `display_name: 'CT-0040'`, rotina "Semanal"); `EXECUTIONS` mistura as duas formas. Por isso `ExecutionHeaderCard` e `ReviewHeaderCards` mostram "Contagem avulsa" nas telas de teste (a rotina de origem das antigas continua coberta em `ExecutionHeaderCard.test.ts`). (3) `executionScopeSchema` não ganhou `item_groups`: entra na Stock-Count 55 com a tela. (4) A verificação no navegador (último critério) fica para o fim da série.

---

## 1. Objetivo

1. **Tirar das telas tudo o que é rotina, agenda e grupos de contagem** (184, 185): a aba "Rotinas" da Visão Geral, os botões "Nova rotina" e "Gerenciar grupos", as telas de rotina (criar, editar, detalhe com histórico, cancelar o dia, iniciar ocorrência) e as de grupos de contagem (lista, criar, editar). O código que só elas usavam sai junto.
2. **Visão Geral só de contagens:** os indicadores "Programadas hoje" e "Atrasadas" saem do contrato (Stock-Count 53 §4.2). Ficam três cartões e a lista de contagens, sem abas.
3. **O nome da contagem aparece em todas as telas** (188, ADR-004 §2.5): o título de cada contagem passa a ser o `display_name` que o servidor monta (nome, senão `CT-NNNN`). A busca da lista procura também no nome.
4. **Acompanhar a mudança de `/responsibles`** (Stock-Count 53 §4.3): a lista passa a trazer cozinheiros, e os seletores de responsável **da contagem** (filtro, atribuir, contagem corretiva e tardia, recontagem) continuam só com admin e estoquista.

## 2. Escopo

**Dentro do escopo**
- Remoção das rotas, telas, componentes, composables, schemas, serviços, utilitários, fixtures e testes listados na §3.1.
- `StockCountView` sem abas, sem rotinas e sem os botões de rotina e de grupos.
- `OverviewStatCards` com três cartões.
- `executionSchema` com `name` e `display_name`; o título das contagens por `executionTitle` em todas as telas que hoje usam `executionOriginText`.
- Busca da lista com o novo texto de ajuda.
- `responsibleSchema` com `cook`; `useResponsibles` sem cozinheiros por padrão.

**Fora do escopo**
- **Tela "Nova Contagem"** (nome, escopos `all`, `item_groups` e `items`, responsável por cartão): **Stock-Count 55**. A `AdHocView` continua como está nesta spec, com as abas "Categorias" e "Grupos". As chamadas de que ela ainda depende ficam (§3.3) e saem na 55. Entre a 54 e a 55 a criação de contagem não funciona, porque o backend já exige `name` e já removeu `/stock-count/groups/options` (Stock-Count 49 D7; uma branch e um PR para a série).
- Nome nos diálogos da contagem corretiva e da tardia: **Stock-Count 55** (é abertura de contagem).
- Responsável e envio por cartão, finalização, cozinheiro: **Stock-Count 56 e 57**.
- Filtros de histórico da lista: **ficam**. "Origem: Rotina" continua no filtro, porque as contagens antigas abertas por rotina existem e o backend mantém o filtro (Stock-Count 53 §2, 201).
- `ExecutionHeaderCard` e `ReviewHeaderCards` continuam mostrando a rotina de origem de uma contagem antiga (201).

## 3. Arquivos afetados

Conferidos no código em 2026-12-21 (branch `feat/stock-count-remodel`, commit `a9d1822`). Todos os caminhos abaixo são relativos a `frontend/src/features/stock-count/`, salvo indicação.

### 3.1. Removidos (pergunta P1)

Cada arquivo foi conferido com `grep`: depois da remoção, nenhum arquivo que fica o importa.

| Pasta | Arquivos (com o `.test.ts` e o `.stories.ts` de cada um, quando existem) |
|-------|------|
| `views/` | `GroupsView.vue`, `GroupFormView.vue`, `RoutineFormView.vue`, `RoutineDetailView.vue` |
| `components/` | `AddGroupsDialog.vue`, `AddItemsDialog.vue`, `CancelDayDialog.vue`, `GroupActionsMenu.vue`, `GroupFormFields.vue`, `GroupsFilters.vue`, `GroupsTable.vue`, `OrderedItemsList.vue`, `RoutineFormFields.vue`, `RoutineGroupsSection.vue`, `RoutineHeaderCard.vue`, `RoutineHistoryTable.vue`, `RoutineRowMenu.vue`, `RoutineScopeSection.vue`, `RoutinesFilters.vue`, `RoutinesTable.vue`, `ScheduleFields.vue` |
| `composables/` | `useCancelDay.ts`, `useGroup.ts`, `useGroupForm.ts`, `useGroups.ts`, `useGroupsFilters.ts`, `useHistoryFilters.ts`, `useRoutine.ts`, `useRoutineForm.ts`, `useRoutineHistory.ts`, `useRoutinePreview.ts`, `useRoutines.ts`, `useSaveGroup.ts`, `useSaveRoutine.ts`, `useSetGroupStatus.ts`, `useSetRoutineStatus.ts`, `useStartOccurrence.ts`, `useTabTotals.ts` |
| `schemas/` | `cancel-day.schema.ts`, `group-form.schema.ts`, `group.schema.ts`, `routine-detail.schema.ts`, `routine-form.schema.ts`, `routine.schema.ts` |
| `utils/` | `routines.ts` (`ALL_ITEMS_EMPTY_MESSAGE` muda para `utils/executions.ts`, §6.6) |
| raiz da feature | `store.ts` e `store.test.ts` (`useRoutineDraftStore`, só do formulário de rotina) |

### 3.2. Alterados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `route.ts` | alterar | Saem as seis rotas de grupos e de rotinas; comentário do `requireAdmin` sem "groups and routines" (§6.1) |
| `constants.ts` | alterar | Saem os nomes das seis rotas, os limites de grupo e de rotina, as chaves de cache de rotina e de grupo (menos `groupOptions`, §3.3), `ROUTINE_SITUATION_*`, `GROUP_STATUS_*`, as opções de frequência e do período do histórico (§6.2) |
| `types.ts` | alterar | Saem os tipos de rotina, de grupo de contagem, do histórico e de `OverviewTab`; `OverviewFilters` sem `tab` nem `routines` (§6.2) |
| `schemas/overview.schema.ts` | alterar | `overviewSchema` sem `scheduled_today` e `overdue`; `responsibleSchema` com `cook` (§5) |
| `schemas/execution.schema.ts` | alterar | `name` e `display_name` (§5) |
| `schemas/common.schema.ts` | alterar | Saem `frequencySchema` e `routineStatusSchema`, se ficarem sem uso (o `grep` da implementação confirma). `executionOriginSchema` fica com `routine` (201) |
| `schemas/filters.schema.ts` | alterar | Visão Geral sem `aba` e sem os filtros de rotina; saem os filtros da lista de grupos e do histórico da rotina (§6.3) |
| `service/index.ts` | alterar | Compõe `executionsService` no lugar de `routinesService` |
| `service/routines.ts` → `service/executions.ts` | renomear (`git mv`) e alterar | Ficam só `getExecution`, `previewSelection` e `createExecution` (§6.4) |
| `service/groups.ts` | alterar | Saem `listGroups`, `getGroup`, `createGroup`, `updateGroup`, `setGroupStatus`. Ficam `searchItems` e `listCategoryOptions` (§3.3) |
| `service/overview.ts` | alterar | Sai `listRoutines` |
| `service/requests.ts` | alterar | Saem `RoutinePreviewBody` e os parâmetros das listas de rotina, de grupo e do histórico |
| `composables/useOverviewFilters.ts` | alterar | Sem aba e sem filtros de rotina (§6.3) |
| `composables/useResponsibles.ts` | alterar | Opção `withCooks`, desligada por padrão (§6.5) |
| `utils/executions.ts` | alterar | `executionTitle`, `executionOriginNote` e `ALL_ITEMS_EMPTY_MESSAGE` (§6.6) |
| `utils/days.ts` | alterar | Saem `historyDays` e `formatTime` (só rotina e histórico usavam) |
| `utils/index.ts` | alterar | Sem `routines` e sem os símbolos removidos |
| `components/StatusBadge.vue` | alterar | Só `kind: 'execution'` (§6.7) |
| `components/OverviewStatCards.vue` | alterar | Três cartões (§8.2) |
| `components/ExecutionsTable.vue` | alterar | Coluna "Contagem" com o título e a nota de origem; estado vazio sem "rotinas" (§8.3) |
| `components/ExecutionsFilters.test.ts`, `composables/useResponsibles.test.ts` | criar | Casos 16 e 22 |
| `components/ExecutionsFilters.vue` | alterar | Texto da busca (§8.4) |
| `components/SelectionSummary.vue`, `composables/useCreateExecution.ts` | alterar | Import de `ALL_ITEMS_EMPTY_MESSAGE` pelo novo lugar |
| `components/CancelExecutionDialog.vue`, `components/ResultHeader.vue`, `views/ExecutionProgressView.vue`, `views/MeasureView.vue`, `views/ReviewView.vue`, `views/ResultView.vue`, `views/CountReportView.vue` | alterar | `executionTitle` no lugar de `executionOriginText` (§6.6) |
| `views/StockCountView.vue` | alterar | Sem abas, rotinas, "Gerenciar grupos" e "Nova rotina" (§8.1) |
| `test-support/test-utils.ts` | alterar | `LATER_ROUTES` sem as seis rotas |
| `test-support/fixtures/overview.ts` | alterar | `OVERVIEW` sem os dois campos; saem `routine`, `ROUTINES` e `TODAY` (só stories e testes removidos usam); `execution()` com `name` e `display_name`; `RESPONSIBLES` com um cozinheiro (§10) |
| `test-support/fixtures/groups.ts` | alterar | Saem `groupListEntry`, `GROUPS`, `groupItem`, `GROUP_ITEMS` e `group`. Ficam `CATEGORIES`, `itemOption` e `ITEM_OPTIONS` (a `AdHocView` usa até a 55) |
| `test-support/fixtures/executions.ts`, `review.ts` | alterar | `name` e `display_name` nas execuções de exemplo |
| `README.md` (da feature) | alterar | Tabela e propósito sem rotinas, agenda e grupos de contagem; `service/` com `executions` |
| Testes e stories que ficam (§10) | alterar | `StockCountView`, `OverviewStatCards`, `ExecutionsTable`, `ExecutionsFilters`, `StatusBadge`, `useOverviewFilters`, `useResponsibles`, `filters.schema`, `overview.schema`, `execution.schema`, `execution-detail.schema`, `service/index`, `utils/executions`, `utils/days`, `route` e os das telas que trocam o título |

### 3.3. Ficam até a Stock-Count 55

Só a `AdHocView` usa. A Stock-Count 55 troca a seleção e decide o destino de cada um.

| Arquivo ou símbolo | Usado por |
|--------------------|-----------|
| `composables/useGroupOptions.ts`, `service/overview.ts#listGroupOptions`, `groupOptionSchema` (em `schemas/overview.schema.ts`), `stockCountKeys.groupOptions`, fixture `GROUP_OPTIONS` | Aba "Grupos" da avulsa |
| `composables/useCategoryOptions.ts`, `service/groups.ts#listCategoryOptions`, fixture `CATEGORIES` | Aba "Categorias" da avulsa |
| `composables/useItemPicker.ts`, `service/groups.ts#searchItems`, `schemas/item-option.schema.ts` | Aba "Insumos" da avulsa |
| `CountKindCards.vue`, `CompleteCountNotice.vue`, `SelectionScopeTabs.vue`, `SelectionSummary.vue`, `CountSettingsFields.vue`, `ModalityCards.vue` | A avulsa (e o `ModalityCards`, também a corretiva e a tardia) |

**Sem mudança:** `router.ts` e `router.test.ts` (os papéis da rota `contagem` não mudam nesta spec; o cozinheiro entra na Stock-Count 57), `features/inventory`, `shared/`.

## 4. Inventário (sem Figma)

Dispensado (sem Figma nesta série, decisão 203). A Visão Geral mantém o layout de hoje (frame 13 da primeira série), menos a aba e o cartão que saem. Textos desta spec.

## 5. Contrato consumido

| Rota | Uso nesta spec |
|------|----------------|
| `GET /stock-count/overview` | `{ today, in_progress, awaiting_validation, completed_this_month, last_complete_count_at }` (Stock-Count 53 §4.2) |
| `GET /stock-count/executions` | Cada linha com `name` (nulo nas antigas) e `display_name`; `search` também procura no nome (Stock-Count 49 §4) |
| `GET /stock-count/executions/{id}` e as ações que devolvem `ExecutionOut` | `name` e `display_name` |
| `GET /stock-count/responsibles` | `role` pode ser `cook` (Stock-Count 53 §4.3) |

**Deixam de ser chamadas:** `GET`, `POST /stock-count/routines`, `GET`, `PATCH /stock-count/routines/{id}`, `PATCH .../status`, `POST /stock-count/routines/preview`, `POST /stock-count/routines/{id}/occurrences` e `.../occurrences/cancel`, `GET /stock-count/schedule`, `GET`, `POST /stock-count/groups`, `GET`, `PATCH /stock-count/groups/{id}`, `PATCH .../status`. **`GET /stock-count/groups/options` continua chamado pela avulsa e responde 404 até a Stock-Count 55** (§2).

Nenhum código de erro novo nesta spec.

```ts
// schemas/overview.schema.ts
/** OverviewOut (Stock-Count 53 §5): three cards and the cycle notice, no routine. */
export const overviewSchema = z.object({
  today: daySchema,
  in_progress: z.number().int(),
  awaiting_validation: z.number().int(),
  completed_this_month: z.number().int(),
  last_complete_count_at: instantSchema.nullable(),
})

/** ResponsibleOut (Stock-Count 53 §5): the cook is a card responsible only (remodeling decision 189). */
export const responsibleSchema = z.object({
  id: z.uuid(),
  name: z.string(),
  role: z.enum(['admin', 'stockist', 'cook']),
})
```

```ts
// schemas/execution.schema.ts, beside `code`
  /** Null for counts opened before Stock-Count 49 and by routine occurrences (Pr3). */
  name: z.string().nullable(),
  /** The name, else the code: the server's rule (ADR-004 §2.5). Every screen shows this one. */
  display_name: z.string(),
```

## 6. Especificação técnica

### 6.1. `route.ts`

Ficam, filhas de `contagem`: a Visão Geral, `avulsa`, `execucoes/...` (progresso, medição, conferência, resultado, relatório), `cmv` e `cmv/ciclos/:executionId`. Saem `grupos`, `grupos/novo`, `grupos/:groupId`, `rotinas/nova`, `rotinas/:routineId` e `rotinas/:routineId/editar`. Um link antigo para essas URLs cai na página "Página não encontrada" do app, como `/minhas-movimentacoes` (D5).

```ts
/**
 * Admin-only screens (review, report and CMV). The app guard adds up the roles of every matched
 * record, so a child with roles ['admin'] inside this parent would still let the stockist in:
 * the stockist goes back to the overview instead.
 */
export const requireAdmin: NavigationGuard = () => useAuthStore().hasRole('admin') || { name: OVERVIEW_ROUTE_NAME }
```

### 6.2. `constants.ts` e `types.ts`

- Saem: `GROUPS_ROUTE_NAME`, `GROUP_NEW_ROUTE_NAME`, `GROUP_EDIT_ROUTE_NAME`, `ROUTINE_NEW_ROUTE_NAME`, `ROUTINE_ROUTE_NAME`, `ROUTINE_EDIT_ROUTE_NAME`; `GROUP_NAME_MAX`, `GROUP_DESCRIPTION_MAX`, `GROUP_ITEMS_MAX`, `ROUTINE_NAME_MAX`, `ROUTINE_GROUPS_MAX`; `ROUTINE_SITUATION_BADGES`, `ROUTINE_SITUATION_OPTIONS`, `GROUP_STATUS_OPTIONS`, `GROUP_STATUS_BADGES`, as opções de frequência e do período do histórico; em `stockCountKeys`, `routines`, `routinesTotal`, `groups`, `group`, `routine`, `routinePreview`, `routineHistory` (e `executionsTotal`, que só as abas usavam).
- Ficam: `groupOptions` (§3.3), `responsibles`, `ORIGIN_OPTIONS` com "Rotina" (histórico), o fuso do dia local (o comentário perde "of the routines").
- `types.ts`: saem `Frequency`, `RoutineStatus`, `RoutineListEntry`, `Routine`, `RoutinePreview`, `RoutineFormGroup`, `RoutineFormValues`, `GroupListEntry`, `Group`, `GroupItem`, `GroupFormValues`, `GroupFormItem`, `RoutineSituation`, `OverviewTab`, `RoutinesFilters`, `GroupStatusFilter`, `GroupsFilters`, `HistoryFilters`, `HistoryPeriod`, e `routineId` de `ExecutionsQuery`. `GroupOption` fica (§3.3).
- `OverviewFilters` sai: a Visão Geral só tem uma lista, e `useOverviewFilters` passa a devolver `ExecutionsFilters` direto (§6.3).

### 6.3. Filtros da Visão Geral (`filters.schema.ts`, `useOverviewFilters.ts`)

- A URL perde `aba`, `grupo`, `frequencia`. `situacao` passa a ler só a situação da contagem. `busca`, `origem`, `responsavel`, `periodo` e `pagina` continuam com as mesmas palavras.
- Um link antigo com `aba=rotinas` ou `aba=contagens` abre a lista de contagens; o parâmetro é descartado na primeira gravação da URL (`toOverviewQuery` não o escreve).
- `readOverviewQuery(query): ExecutionsFilters` e `toOverviewQuery(filters: ExecutionsFilters)`.
- `useOverviewFilters()` devolve `{ filters, searchText, hasActiveFilters, applySearch, setFilters, setPage, clear }` (`setExecutions` vira `setFilters`; `setTab` e `setRoutines` saem).
- Saem `readGroupsQuery`, `toGroupsQuery`, `readHistoryQuery`, `toHistoryQuery` e os mapas de frequência e de situação da rotina.

### 6.4. Serviço

`service/executions.ts` (renomeado de `routines.ts`) fica com:

```ts
/** The executions outside the overview list: the detail, the selection preview and the creation. */
export const executionsService = {
  async getExecution(id: string): Promise<Execution> { /* unchanged */ },
  async previewSelection(body: SelectionBody): Promise<SelectionPreview> { /* unchanged */ },
  async createExecution(body: CreateExecutionBody): Promise<Execution> { /* unchanged; the body changes in Stock-Count 55 */ },
}
```

`service/index.ts` compõe `overviewService`, `groupsService`, `executionsService`, `itemsService` e `reviewService`. O resto das funções removidas sai do objeto, e os `vi.spyOn(stockCountService, ...)` dos testes removidos saem com eles.

### 6.5. `useResponsibles`

```ts
/**
 * The members who can be responsible (GET /stock-count/responsibles, admin only). The count's
 * responsible is an admin or a stockist; the cook is a card responsible only (remodeling decision
 * 189), so he is left out unless the caller asks for him (Stock-Count 55, the cards).
 */
export function useResponsibles(enabled: Ref<boolean>, options: { withCooks?: boolean } = {}) {
  return useQuery({
    queryKey: stockCountKeys.responsibles,
    queryFn: () => stockCountService.listResponsibles(),
    enabled,
    select: (rows) => (options.withCooks ? rows : rows.filter((row) => row.role !== 'cook')),
  })
}
```

Mesma chave de cache: uma só leitura para as duas formas. Nenhum chamador de hoje passa `withCooks`, então o filtro de responsável, o diálogo de atribuir, a recontagem e as contagens corretiva e tardia continuam só com admin e estoquista.

### 6.6. Título da contagem (`utils/executions.ts`)

```ts
/** The title of a count on every screen: the name, else the code (ADR-004 §2.5; the server builds it). */
export const executionTitle = (execution: Pick<ExecutionListEntry, 'display_name'>): string => execution.display_name

/**
 * The origin of a count without a name (opened before Stock-Count 49, decision 201): the routine
 * it came from, or "Contagem avulsa" / "Contagem corretiva". A named count has none.
 */
export function executionOriginNote(execution: ExecutionListEntry): string | null {
  if (execution.name !== null) return null
  if (execution.routine) return `Rotina ${execution.routine.name}`
  return execution.origin === 'correction' ? 'Contagem corretiva' : 'Contagem avulsa'
}

/** SELECTION_EMPTY of a complete count (moved from utils/routines.ts). */
export const ALL_ITEMS_EMPTY_MESSAGE = 'Os grupos que contam no CMV não têm insumos ativos, nem inativos com saldo.'
```

`executionOriginText` sai. Cada chamador passa a `executionTitle`:

| Arquivo | Uso |
|---------|-----|
| `ExecutionsTable.vue` | Primeira linha da coluna "Contagem" e do cartão do celular; `executionOriginNote` na linha de baixo (§8.3) |
| `CancelExecutionDialog.vue` | Subtítulo "{título} · {situação}" |
| `ResultHeader.vue`, `ExecutionProgressView.vue`, `ReviewView.vue`, `ResultView.vue`, `CountReportView.vue` | Título da tela e a prop `origin`/`name` dos cabeçalhos e diálogos |
| `MeasureView.vue` | O texto `${code}, ${title}` passa a `display_name` quando há nome, e `code` sozinho quando não há (evita "CT-0042, CT-0042") |
| `StockCountView.vue` | `name` do `ReverseCountDialog` |

### 6.7. `StatusBadge`

```ts
const props = defineProps<{
  status: ExecutionStatus
  /** A reversed count stays completed, with "Estornada" beside it (Stock-Count 20 §9.1). */
  reversed?: boolean
}>()
```

A prop `kind` sai (só existia para a rotina) e `ROUTINE_SITUATION_BADGES` deixa de ser importado. Os chamadores que ficam (`ResultHeader`, `ExecutionProgressView`, `ReviewView` e, se passar, `ExecutionsTable`) param de passar `kind="execution"`.

## 7. Dados

Sem consulta nova. Saem as consultas de rotinas, totais das abas, grupos, detalhe de rotina, prévia de rotina e histórico. `useOverview`, `useExecutions` e `useResponsibles` continuam, com os schemas da §5.

## 8. Componentes e telas

### 8.1. `StockCountView` (Visão Geral)

- Subtítulo: **"Acompanhe as contagens e valide os resultados."**
- Botões do cabeçalho: "CMV por período" (admin, como hoje) e **"Nova contagem"** (admin e estoquista, ainda para `AD_HOC_ROUTE_NAME`; a 55 troca a rota). "Nova contagem" passa a ser o botão principal (`variant` padrão, ícone `Plus`), porque é a única forma de abrir contagem (187). No celular, o menu "+" mantém os dois itens.
- Sai o `BaseSegmentedControl` das abas. O `h2` invisível passa a ser "Contagens".
- Saem `RoutinesFilters`, `RoutinesTable`, `CancelDayDialog`, `useRoutines`, `useTabTotals`, `useGroupOptions`, `useSetRoutineStatus`, `useCancelDay` e o alerta de erro de rotina.
- Ficam: o alerta do ciclo, os cartões, `ExecutionsFilters`, `ExecutionsTable` com o menu da linha (atribuir, cancelar, resultado, relatório, corretiva e estorno), o rodapé da tabela e os diálogos de atribuir, cancelar e estornar.

### 8.2. `OverviewStatCards`

Três cartões, nesta ordem: "Em andamento", "Aguardando validação", "Concluídas no mês" (mesmos ícones e tons de hoje). Grade `grid-cols-1 @md:grid-cols-3`. "Programadas hoje" sai.

### 8.3. `ExecutionsTable`

| Onde | Hoje | Agora |
|------|------|-------|
| Cabeçalho da coluna | "Contagem / Origem" | **"Contagem"** |
| Primeira linha | `executionOriginText` | `executionTitle` (o nome; `CT-NNNN` nas antigas) |
| Linha de baixo (nova, `text-sm text-text-muted`, `data-part="origin-note"`) | — | `executionOriginNote`, só nas contagens sem nome: "Rotina Semanal", "Contagem avulsa" ou "Contagem corretiva" |
| Estado vazio sem filtros | "As contagens iniciadas pelas rotinas ou criadas como avulsas aparecem aqui." | **"As contagens criadas em \"Nova contagem\" aparecem aqui."** |

A coluna "Código" não muda. O cartão do celular segue a mesma regra.

### 8.4. `ExecutionsFilters`

Busca: placeholder **"Buscar por nome, código ou insumo..."** e `aria-label` **"Buscar por nome, código ou insumo"**. O filtro "Origem" mantém "Rotina", "Avulsa" e "Corretiva" (histórico, 201).

### 8.5. Ações e erros

Nenhuma ação nova e nenhum código de erro novo. As mensagens de limitação da série (decisão 8 do acordo) entram nas Stock-Count 55 a 58, onde há ação nova.

## 9. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O título é sempre o `display_name`; a origem aparece numa linha de baixo só nas contagens sem nome | ADR-004 §2.5: a regra do título mora no servidor. Sem a linha de baixo, a contagem antiga mostraria "CT-0042" duas vezes (código e título) sem dizer de onde veio |
| D2 | A remoção do código de rotina e de grupos de contagem vem inteira nesta spec, menos o que a avulsa ainda usa (§3.3) | O backend já tirou as rotas (Stock-Count 53). Deixar telas que respondem 404 não serve a ninguém. O que a avulsa usa sai na 55, junto com a tela nova |
| D3 | `useResponsibles` filtra o cozinheiro por padrão, com `withCooks` para o cartão | O responsável da contagem continua admin ou estoquista (`RESPONSIBLE_ROLES`, Stock-Count 51 D6). Uma chave de cache só, porque é a mesma leitura |
| D4 | A Visão Geral perde as abas e o total ao lado delas | Só sobra uma lista. O total continua no rodapé da tabela |
| D5 | URLs antigas de rotina e de grupos caem na "Página não encontrada", sem redirecionamento | Mesmo tratamento de `/minhas-movimentacoes` (`router.test.ts`). Telas internas, sem link externo conhecido |
| D6 | "Nova contagem" vira o botão principal do cabeçalho | Única forma de abrir contagem (187); "Nova rotina", que era o principal, sai |
| D7 | `service/routines.ts` vira `service/executions.ts` | O que sobra nele são as leituras e a criação da execução |
| D8 | O filtro "Origem: Rotina" fica | As contagens antigas abertas por rotina continuam (201) e o backend mantém o filtro (Stock-Count 53 §2) |

## 10. Ajustes em outras specs e testes existentes

**Notas de revisão a aplicar ao concluir** (um parágrafo cada, "telas removidas na Stock-Count 54"): [Stock-Count 07](./SPEC-07-FRONT-BASE-OVERVIEW-STOCK-COUNT.md) (abas e cartão "Programadas hoje"), [08](./SPEC-08-FRONT-GROUPS-STOCK-COUNT.md) (grupos), [09](./SPEC-09-FRONT-ROUTINES-AD-HOC-STOCK-COUNT.md) (rotinas; a avulsa continua até a 55), [26](./SPEC-26-FRONT-ALL-ITEMS-ROUTINE-STOCK-COUNT.md) (rotina "Todos os insumos") e [37](./SPEC-37-FRONT-COUNT-KIND-STOCK-COUNT.md) (a parte da rotina).

**Testes removidos** (com os arquivos da §3.1): os `.test.ts` dos componentes, composables, schemas, views e utilitários removidos, e `store.test.ts`.

**Testes que mudam:**

| Teste | Hoje | Depois |
|-------|------|--------|
| `views/StockCountView.test.ts` | Abas, aba Rotinas, "Nova rotina", "Gerenciar grupos" | Casos 01 a 05; os casos de rotina saem |
| `components/OverviewStatCards.test.ts` | Quatro cartões | Caso 06 |
| `components/ExecutionsTable.test.ts` | Título pela origem | Casos 07 a 09 |
| `components/StatusBadge.test.ts` | `kind` `routine` e `execution` | Só execução |
| `composables/useOverviewFilters.test.ts`, `schemas/filters.schema.test.ts` | Aba e filtros de rotina; grupos e histórico | Casos 10 a 12; os casos de rotina, grupos e histórico saem |
| `schemas/overview.schema.test.ts` | `OVERVIEW` com os dois campos; `ROUTINES` | Casos 13 e 14 |
| `schemas/execution.schema.test.ts`, `execution-detail.schema.test.ts` | Sem `name` | Caso 15 |
| `service/index.test.ts` | Rotinas, grupos e ocorrências | Os casos dessas rotas saem |
| `route.test.ts` | "opens the groups list...", "opens the routine detail and the ad hoc count..." | Caso 17; a avulsa continua coberta |
| `utils/executions.test.ts` | `executionOriginText` | Casos 18 a 20 |
| `utils/days.test.ts` | `historyDays`, `formatTime` | Os casos dessas funções saem |
| Testes das telas com título (`ExecutionProgressView`, `ReviewView`, `ResultView`, `CountReportView`, `MeasureView`, `CancelExecutionDialog`, `ResultHeader`) | Título pela origem | Esperam o `display_name` da fixture (caso 21) |
| `test-support/fixtures/*` | Sem `name` | `execution()` com `name: 'Câmara fria — sexta'` e `display_name` igual; uma fixture antiga com `name: null` e `display_name: 'CT-0040'` |

`grep -rn "routine\|Routine\|GROUPS_ROUTE\|GROUP_NEW\|GROUP_EDIT\|useGroups\b\|scheduled_today\|executionOriginText" frontend/src` de novo antes de implementar.

## 11. Critérios de aceite

- [x] As telas, os componentes e o código da §3.1 não existem mais; nenhum arquivo que fica os importa.
- [x] A Visão Geral mostra três cartões e só a lista de contagens, com "CMV por período" (admin) e "Nova contagem" (admin e estoquista) (casos 01 a 06).
- [x] Cada contagem aparece com o nome; a antiga, com o código e a linha de origem, em todas as telas (casos 07 a 09, 18 a 21).
- [x] A busca diz "nome, código ou insumo" e o filtro de origem mantém "Rotina" (caso 16).
- [x] `/responsibles` com cozinheiro passa no schema, e os seletores de responsável da contagem não o mostram (casos 14 e 22).
- [x] `/contagem/rotinas/...` e `/contagem/grupos...` caem na "Página não encontrada" (caso 17).
- [x] `npm run test`, `npm run lint` e `npx vue-tsc --noEmit -p tsconfig.app.json` sem erro.
- [ ] Verificação no navegador (skill `verify`) ao fim da série: Visão Geral, lista com contagem antiga e nova, menu do celular.

## 12. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `views/StockCountView.test.ts` | Admin abre a Visão Geral | Botões "CMV por período" e "Nova contagem"; sem "Nova rotina" nem "Gerenciar grupos"; sem abas |
| 02 | `views/StockCountView.test.ts` | Estoquista abre a Visão Geral | Só "Nova contagem" |
| 03 | `views/StockCountView.test.ts` | Celular, admin | Menu "+" com "CMV por período" e "Nova contagem" |
| 04 | `views/StockCountView.test.ts` | Carregamento | Nenhuma chamada a `/stock-count/routines` nem a `/stock-count/groups` (o serviço não tem mais essas funções; `listGroupOptions` não é chamado pela Visão Geral) |
| 05 | `views/StockCountView.test.ts` | Estornar pelo menu da linha | O diálogo recebe o `display_name` como nome |
| 06 | `components/OverviewStatCards.test.ts` | `OVERVIEW` | Três cartões, nesta ordem, com os valores; erro mostra "—" nos três |
| 07 | `components/ExecutionsTable.test.ts` | Contagem com nome | Primeira linha "Câmara fria — sexta"; sem `origin-note` |
| 08 | `components/ExecutionsTable.test.ts` | Contagem antiga de rotina, sem nome | Primeira linha "CT-0040"; `origin-note` "Rotina Semanal" |
| 09 | `components/ExecutionsTable.test.ts` | Lista vazia sem filtros | "As contagens criadas em \"Nova contagem\" aparecem aqui." |
| 10 | `schemas/filters.schema.test.ts` | `?aba=rotinas&busca=x` | Filtros de contagem com `search: 'x'`; `toOverviewQuery` não escreve `aba` |
| 11 | `schemas/filters.schema.test.ts` | `?situacao=aguardando&origem=rotina&pagina=2` | `status: 'awaiting_validation'`, `origin: 'routine'`, `page: 2`, e a volta para a URL igual |
| 12 | `composables/useOverviewFilters.test.ts` | `setFilters` e `clear` | Gravam e limpam a URL sem `aba` |
| 13 | `schemas/overview.schema.test.ts` | Resposta sem `scheduled_today` e `overdue` | Passa; com os campos a mais, passa também (o zod descarta) |
| 14 | `schemas/overview.schema.test.ts` | Responsável `role: 'cook'` | Passa |
| 15 | `schemas/execution.schema.test.ts` | Com `name: null` e `display_name: 'CT-0040'`; sem `display_name` | O primeiro passa; o segundo falha |
| 16 | `components/ExecutionsFilters.test.ts` (novo) | Campo de busca | Placeholder "Buscar por nome, código ou insumo..."; origem com "Rotina", "Avulsa" e "Corretiva" |
| 17 | `route.test.ts` | Nomes das rotas filhas de `contagem` | Sem `contagem-grupos`, `contagem-grupo-novo`, `contagem-grupo-editar`, `contagem-rotina-nova`, `contagem-rotina`, `contagem-rotina-editar`; a avulsa continua para admin e estoquista |
| 18 | `utils/executions.test.ts` | `executionTitle` | Devolve o `display_name` |
| 19 | `utils/executions.test.ts` | `executionOriginNote` com nome | `null` |
| 20 | `utils/executions.test.ts` | `executionOriginNote` sem nome: rotina, avulsa, corretiva | "Rotina Semanal", "Contagem avulsa", "Contagem corretiva" |
| 21 | `views/ExecutionProgressView.test.ts`, `ReviewView.test.ts`, `ResultView.test.ts`, `CountReportView.test.ts` | Título da tela | O `display_name` da execução |
| 22 | `composables/useResponsibles.test.ts` (novo) | Lista com admin, estoquista e cozinheiro | Sem `withCooks`: os dois primeiros; com `withCooks`: os três; uma só chamada à API para as duas formas |
| 23 | `views/MeasureView.test.ts` | Contagem antiga sem nome | O texto da origem mostra "CT-0040" uma vez só |

## 13. Perguntas antes da aprovação

| # | Pergunta | Recomendação |
|---|----------|--------------|
| P1 | Apagar os arquivos da §3.1, que o agente não criou (`AGENT.md` §6.2). A aprovação desta spec vale também como essa confirmação, como na Stock-Count 53 (P1)? | **Sim.** A lista está fechada e conferida com `grep`; a implementação não apaga nada fora dela |
| P2 | Contagem antiga, sem nome: título "CT-0040" com a linha de origem embaixo (D1)? | **Sim (A).** Alternativas: B, título "Sem nome" em cinza (contradiz o `display_name` do servidor); C, título igual ao de hoje, pela origem (o frontend passaria a ter duas regras de título) |
