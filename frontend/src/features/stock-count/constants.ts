import type { BadgeTone, SelectOption } from '@/shared/components'

import type { SelectionBody } from './schemas/ad-hoc-form.schema'
import type { RoutinePreviewBody } from './service'
import type { RingTone } from './utils/cmv'
import type {
  AccuracyBand,
  ExecutionOriginFilter,
  ExecutionsQuery,
  ExecutionStatus,
  ExecutionStatusFilter,
  BaseUnit,
  Frequency,
  GroupStatus,
  GroupsFilters,
  HistoryPeriod,
  ItemSearch,
  ItemBadge,
  ItemsQuery,
  ItemTypeFilter,
  Modality,
  PeriodPreset,
  RoutineSituation,
  ResultFilters,
  RoutinesFilters,
  Unit,
  Divergence,
} from './types'

// --- routes (Stock-Count 07 §5) -----------------------------------------------------------------
// Every name is fixed here; each later spec registers its own route (D1).

/** The module (menu, breadcrumb); it opens the overview. */
export const STOCK_COUNT_ROUTE_NAME = 'contagem'
export const OVERVIEW_ROUTE_NAME = 'contagem-visao-geral'
export const GROUPS_ROUTE_NAME = 'contagem-grupos'
export const GROUP_NEW_ROUTE_NAME = 'contagem-grupo-novo'
export const GROUP_EDIT_ROUTE_NAME = 'contagem-grupo-editar'
export const ROUTINE_NEW_ROUTE_NAME = 'contagem-rotina-nova'
export const ROUTINE_ROUTE_NAME = 'contagem-rotina'
export const ROUTINE_EDIT_ROUTE_NAME = 'contagem-rotina-editar'
export const AD_HOC_ROUTE_NAME = 'contagem-avulsa'
export const EXECUTION_ROUTE_NAME = 'contagem-execucao'
export const MEASURE_ROUTE_NAME = 'contagem-medicao'
export const REVIEW_ROUTE_NAME = 'contagem-conferencia'
export const RESULT_ROUTE_NAME = 'contagem-resultado'
/** The report of a validated count (Stock-Count 21): "Ver relatório" waits for the route. */
export const REPORT_ROUTE_NAME = 'contagem-relatorio'
/** The CMV by closed cycle (Stock-Count 24 and 32): "Ver CMV por período". */
export const CMV_ROUTE_NAME = 'contagem-cmv'
/** The detail of a cycle, item by item (Stock-Count 32 §10.6). */
export const CYCLE_ROUTE_NAME = 'contagem-ciclo'
/** The operational day turns at 4 a.m. (count decision 131), as the backend. */
export const OPERATIONAL_DAY_START_HOUR = 4
/** The longest period of the CMV, in days (Stock-Count 23). */
export const CMV_PERIOD_MAX_DAYS = 366
/** The lots of the production feature (F09 "Ver lote", searched by the code). */
export const LOTS_ROUTE_NAME = 'producao-lotes'

// --- lists --------------------------------------------------------------------------------------

export const PAGE_SIZE = 20
/** Group limits of the API (Stock-Count 02). */
export const GROUP_NAME_MAX = 120
export const GROUP_DESCRIPTION_MAX = 1000
export const GROUP_ITEMS_MAX = 500
/** The add items dialog reads one page of up to 100 items (§9.4). */
export const ITEM_SEARCH_SIZE = 100
export const ITEM_SEARCH_MIN = 2
/** Routine and execution limits of the API (Stock-Count 03 and 04). */
export const ROUTINE_NAME_MAX = 120
export const ROUTINE_GROUPS_MAX = 20
export const TEXT_MAX = 1000
export const REASON_MIN = 10
export const REASON_MAX = 500
export const EXECUTION_ITEMS_MAX = 1000

/** The item groups screen of the inventory: a path, not an import (the features do not import each other). */
export const ITEM_GROUPS_PATH = '/estoque/grupos'
/** COUNT_NO_CMV_GROUPS (Stock-Count 35, shown by Stock-Count 37 §5): no item group counts in the CMV. */
export const NO_CMV_GROUPS_MESSAGE =
  'Nenhum grupo de insumos conta no CMV. Marque "Conta no CMV" em ao menos um grupo para fazer a contagem completa.'
/** Measurement (Stock-Count 10): parts per item, items per page, pause before the autosave. */
export const MEASUREMENTS_MAX = 20
export const ITEMS_PAGE_SIZE = 50
export const AUTOSAVE_DEBOUNCE_MS = 600
/** The `:groupId` of an execution without groups: every item, no group filter (D9). */
export const ALL_ITEMS_GROUP = 'todos'
/** The previews wait for a pause in the changes (§8). */
export const PREVIEW_DEBOUNCE_MS = 400
export const SEARCH_MAX = 120
export const SEARCH_DEBOUNCE_MS = 300
/** The local day of the routines (Stock-Count 01: America/Sao_Paulo in the V1). */
export const TIME_ZONE = 'America/Sao_Paulo'

// --- cache --------------------------------------------------------------------------------------

/** Every key starts with 'stock-count': one invalidation of ['stock-count'] reaches every screen. */
export const stockCountKeys = {
  all: ['stock-count'] as const,
  overview: ['stock-count', 'overview'] as const,
  routines: (query: RoutinesFilters) => ['stock-count', 'routines', 'list', query] as const,
  routinesTotal: ['stock-count', 'routines', 'total'] as const,
  executions: (query: ExecutionsQuery) => ['stock-count', 'executions', 'list', query] as const,
  executionsTotal: ['stock-count', 'executions', 'total'] as const,
  groupOptions: ['stock-count', 'groups', 'options'] as const,
  responsibles: ['stock-count', 'responsibles'] as const,
  groups: (filters: GroupsFilters) => ['stock-count', 'groups', 'list', filters] as const,
  group: (id: string) => ['stock-count', 'groups', 'detail', id] as const,
  itemSearch: (query: ItemSearch) => ['stock-count', 'items', 'search', query] as const,
  categoryOptions: ['stock-count', 'categories', 'options'] as const,
  routine: (id: string) => ['stock-count', 'routines', 'detail', id] as const,
  routinePreview: (body: RoutinePreviewBody | null) => ['stock-count', 'routines', 'preview', body] as const,
  routineHistory: (id: string, query: ExecutionsQuery) => ['stock-count', 'executions', 'history', id, query] as const,
  execution: (id: string) => ['stock-count', 'executions', 'detail', id] as const,
  items: (id: string, query: ItemsQuery) => ['stock-count', 'executions', 'detail', id, 'items', query] as const,
  allItems: (id: string) => ['stock-count', 'executions', 'detail', id, 'all-items'] as const,
  pendingItems: (id: string) => ['stock-count', 'executions', 'detail', id, 'pending'] as const,
  result: (id: string, filters: ResultFilters) => ['stock-count', 'executions', 'detail', id, 'result', filters] as const,
  resultSummary: (id: string) => ['stock-count', 'executions', 'detail', id, 'summary'] as const,
  excluded: (id: string) => ['stock-count', 'executions', 'detail', id, 'excluded'] as const,
  lots: (id: string, itemId: string) => ['stock-count', 'executions', 'detail', id, 'lots', itemId] as const,
  rounds: (id: string, itemId: string) => ['stock-count', 'executions', 'detail', id, 'rounds', itemId] as const,
  itemLabels: (id: string, itemId: string) => ['stock-count', 'executions', 'detail', id, 'labels', itemId] as const,
  pendings: (id: string) => ['stock-count', 'executions', 'detail', id, 'pendings'] as const,
  pendingsPreview: (id: string, discards: string[]) => ['stock-count', 'executions', 'detail', id, 'pendings', 'preview', ...discards] as const,
  events: (id: string) => ['stock-count', 'executions', 'detail', id, 'events'] as const,
  report: (id: string) => ['stock-count', 'executions', 'detail', id, 'report'] as const,
  cmvCycles: (start: string, end: string) => ['stock-count', 'cmv', start, end] as const,
  cycle: (executionId: string) => ['stock-count', 'cmv', 'cycle', executionId] as const,
  resultItems: (id: string, divergence: Divergence) => ['stock-count', 'executions', 'detail', id, 'result-all', divergence] as const,
  selectionPreview: (body: SelectionBody | null) => ['stock-count', 'executions', 'preview', body] as const,
}

// --- labels and tones (§9.1) --------------------------------------------------------------------

export const FREQUENCY_LABELS: Record<Frequency, string> = {
  daily: 'Diária',
  weekly: 'Semanal',
  biweekly: 'Quinzenal',
  monthly: 'Mensal',
}

/** Index 0 = Sunday, as Date.getDay(); ISO weekdays (1 = Monday, 7 = Sunday) go through % 7. */
export const WEEKDAY_SHORT = ['Dom', 'Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb'] as const

export const ROUTINE_SITUATION_BADGES: Record<RoutineSituation, { label: string; tone: BadgeTone }> = {
  scheduled: { label: 'Programada', tone: 'neutral' },
  in_progress: { label: 'Em andamento', tone: 'brand' },
  awaiting_validation: { label: 'Aguardando validação', tone: 'amber' },
  paused: { label: 'Pausada', tone: 'neutral' },
}

export const EXECUTION_STATUS_BADGES: Record<ExecutionStatus, { label: string; tone: BadgeTone }> = {
  draft: { label: 'Rascunho', tone: 'neutral' },
  in_progress: { label: 'Em andamento', tone: 'brand' },
  awaiting_validation: { label: 'Aguardando validação', tone: 'amber' },
  completed: { label: 'Concluída', tone: 'success' },
  cancelled: { label: 'Cancelada', tone: 'danger' },
}

// --- filter options (§9.3, proposed texts: D6) ---------------------------------------------------

export const FREQUENCY_OPTIONS: SelectOption[] = [
  { value: null, label: 'Frequência' },
  ...(Object.entries(FREQUENCY_LABELS) as [Frequency, string][]).map(([value, label]) => ({ value, label })),
]

export const ROUTINE_SITUATION_OPTIONS: SelectOption[] = [
  { value: null, label: 'Situação' },
  { value: 'scheduled', label: 'Programada' },
  { value: 'in_progress', label: 'Em andamento' },
  { value: 'awaiting_validation', label: 'Aguardando validação' },
  { value: 'paused', label: 'Pausada' },
] satisfies { value: RoutineSituation | null; label: string }[]

export const EXECUTION_STATUS_OPTIONS: SelectOption[] = [
  { value: null, label: 'Situação' },
  ...(Object.entries(EXECUTION_STATUS_BADGES) as [ExecutionStatusFilter, { label: string }][]).map(([value, badge]) => ({
    value,
    label: badge.label,
  })),
]

export const ORIGIN_OPTIONS: SelectOption[] = [
  { value: null, label: 'Origem' },
  { value: 'routine', label: 'Rotina' },
  { value: 'ad_hoc', label: 'Avulsa' },
  { value: 'correction', label: 'Corretiva' },
] satisfies { value: ExecutionOriginFilter | null; label: string }[]

export const PERIOD_OPTIONS: SelectOption[] = [
  { value: null, label: 'Todo o período' },
  { value: 'today', label: 'Hoje' },
  { value: 'week', label: 'Esta semana' },
  { value: 'month', label: 'Este mês' },
  { value: 'last-30', label: 'Últimos 30 dias' },
] satisfies { value: PeriodPreset | null; label: string }[]

// --- groups (Stock-Count 08) ---------------------------------------------------------------------

export const GROUP_STATUS_OPTIONS: SelectOption[] = [
  { value: null, label: 'Todas as situações' },
  { value: 'active', label: 'Ativos' },
  { value: 'inactive', label: 'Inativos' },
]

/** "Tipo" of the add items dialog (§9.4) and the badge of each item. */
export const ITEM_TYPE_LABELS: Record<ItemTypeFilter, string> = { raw: 'Bruto', resale: 'Revenda', semi_prepared: 'Produzido' }
export const ITEM_TYPE_TONES: Record<ItemTypeFilter, BadgeTone> = { raw: 'neutral', resale: 'info', semi_prepared: 'violet' }
export const ITEM_TYPE_OPTIONS: SelectOption[] = [
  { value: null, label: 'Tipo' },
  ...(Object.entries(ITEM_TYPE_LABELS) as [ItemTypeFilter, string][]).map(([value, label]) => ({ value, label })),
]


// --- routines and ad hoc counts (Stock-Count 09) -----------------------------------------------------

/** The frequency of the form: no "all" option. */
export const FREQUENCY_FORM_OPTIONS: SelectOption[] = (Object.entries(FREQUENCY_LABELS) as [Frequency, string][]).map(([value, label]) => ({
  value,
  label,
}))

/** The chips of the days, from Sunday as the frame; the value is the ISO weekday (7 = Sunday). */
export const WEEKDAY_CHIPS = [7, 1, 2, 3, 4, 5, 6].map((weekday) => ({
  value: String(weekday),
  label: WEEKDAY_SHORT[weekday % 7]!.toUpperCase(),
}))

export const MONTH_DAY_OPTIONS: SelectOption[] = Array.from({ length: 31 }, (_, index) => ({ value: String(index + 1), label: String(index + 1) }))

export const MODALITY_LABELS: Record<Modality, string> = { blind: 'Cega', open: 'Aberta' }

/** The time zone of the V1, read only (decision 9). */
export const TIME_ZONE_LABEL = 'America/Sao_Paulo (Brasília)'

/** The period filter of the history of a routine (§8): 30 days by default. */
export const HISTORY_PERIOD_OPTIONS: SelectOption[] = [
  { value: 'last-30', label: 'Últimos 30 dias' },
  { value: 'last-90', label: 'Últimos 90 dias' },
  { value: 'all', label: 'Todo o período' },
] satisfies { value: HistoryPeriod; label: string }[]

// --- progress and measurement (Stock-Count 10) -----------------------------------------------------

/** The units a quantity can be typed in, by the base unit of the item (no conversion across bases). */
export const UNITS_BY_BASE: Record<BaseUnit, Unit[]> = { g: ['kg', 'g'], ml: ['l', 'ml'], un: ['un'] }
/** Base units per unit: kg and l are 1000 g and 1000 ml. */
export const UNIT_FACTORS: Record<Unit, string> = { kg: '1000', g: '1', l: '1000', ml: '1', un: '1' }
export const UNIT_LABELS: Record<Unit, string> = { kg: 'kg', g: 'g', l: 'L', ml: 'ml', un: 'un' }

export const ITEM_STATUS_BADGES: Record<ItemBadge, { label: string; tone: BadgeTone }> = {
  counted: { label: 'Contado', tone: 'success' },
  pending: { label: 'Pendente', tone: 'neutral' },
  zero: { label: 'Zero informado', tone: 'amber' },
  excluded: { label: 'Excluído', tone: 'neutral' },
}

export const GROUP_STATUS_BADGES: Record<GroupStatus, { label: string; tone: BadgeTone }> = {
  pending: { label: 'Pendente', tone: 'neutral' },
  partial: { label: 'Parcial', tone: 'amber' },
  complete: { label: 'Completo', tone: 'success' },
}

// --- review and validation (Stock-Count 11) -----------------------------------------------------------

export const DIVERGENCE_OPTIONS: { value: Divergence; label: string; adminOnly?: boolean }[] = [
  { value: 'all', label: 'Todas as divergências' },
  { value: 'shortage', label: 'Faltas' },
  { value: 'surplus', label: 'Sobras' },
  { value: 'zero', label: 'Sem divergência' },
  { value: 'moved', label: 'Movimentados' },
  { value: 'no_cost', label: 'Sem custo', adminOnly: true },
]

/** Routes of other features, written as text (no import between features, rule 3). */
export const NEW_SALES_ROUTE_NAME = 'vendas-novo'
export const MOVEMENTS_ROUTE_NAME = 'movimentacoes'
/** "Ver OP →" of the warnings (Stock-Count 19): the order of production. */
export const ORDER_ROUTE_NAME = 'producao-ordem'

// --- result (Stock-Count 12) ---------------------------------------------------------------------

/** The trail is read in one page of 50, newest first (§8). */
export const EVENTS_PAGE_SIZE = 50
/** The color of each accuracy band, only tokens of style.css (AA on the surface), and the name a
 * screen reader hears next to the number: the color is never the only information (Stock-Count 14 §6.4). */
export const ACCURACY_BANDS: Record<AccuracyBand, { className: string; label: string }> = {
  good: { className: 'text-success-text', label: 'boa' },
  attention: { className: 'text-amber', label: 'atenção' },
  low: { className: 'text-danger', label: 'baixa' },
  critical: { className: 'text-danger-text', label: 'crítica' },
}

// --- the rings of the "CMV do ciclo" card (Stock-Count 34 D7) ------------------------------------

/** The color of each slice, in the ring (fill) and in its legend marker (marker). Where style.css has no
 * token, the default palette of Tailwind, as the spec decided. "others" is not in the frame: neutral. */
export const RING_TONE_CLASSES: Record<RingTone, { fill: string; marker: string }> = {
  cmv: { fill: 'fill-primary', marker: 'bg-primary' },
  stock: { fill: 'fill-border-strong', marker: 'bg-border-strong' },
  unexplained: { fill: 'fill-slate-700', marker: 'bg-slate-700' },
  production: { fill: 'fill-teal-600', marker: 'bg-teal-600' },
  adjustments: { fill: 'fill-amber-500', marker: 'bg-amber-500' },
  losses: { fill: 'fill-rose-600', marker: 'bg-rose-600' },
  others: { fill: 'fill-text-muted', marker: 'bg-text-muted' },
}
