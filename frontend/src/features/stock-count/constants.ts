import type { BadgeTone, SelectOption } from '@/shared/components'

import type {
  ExecutionOriginFilter,
  ExecutionsQuery,
  ExecutionStatus,
  ExecutionStatusFilter,
  Frequency,
  GroupsFilters,
  ItemSearch,
  ItemTypeFilter,
  PeriodPreset,
  RoutineSituation,
  RoutinesFilters,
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

// --- lists --------------------------------------------------------------------------------------

export const PAGE_SIZE = 20
/** Group limits of the API (Stock-Count 02). */
export const GROUP_NAME_MAX = 120
export const GROUP_DESCRIPTION_MAX = 1000
export const GROUP_ITEMS_MAX = 500
/** The add items dialog reads one page of up to 100 items (§9.4). */
export const ITEM_SEARCH_SIZE = 100
export const ITEM_SEARCH_MIN = 2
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
export const ITEM_TYPE_LABELS: Record<ItemTypeFilter, string> = { raw: 'Bruto', resale: 'Revenda', semi_prepared: 'Semi-preparado' }
export const ITEM_TYPE_TONES: Record<ItemTypeFilter, BadgeTone> = { raw: 'neutral', resale: 'info', semi_prepared: 'violet' }
export const ITEM_TYPE_OPTIONS: SelectOption[] = [
  { value: null, label: 'Tipo' },
  ...(Object.entries(ITEM_TYPE_LABELS) as [ItemTypeFilter, string][]).map(([value, label]) => ({ value, label })),
]

