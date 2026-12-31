import type { BadgeTone, SelectOption } from '@/shared/components'

import type { SelectionBody } from './schemas/new-count-form.schema'
import type { RingTone } from './utils/cmv'
import type {
  AccuracyBand,
  ExecutionOriginFilter,
  ExecutionsQuery,
  ExecutionStatus,
  ExecutionStatusFilter,
  BaseUnit,
  ItemSearch,
  ItemBadge,
  ItemsQuery,
  ItemTypeFilter,
  Modality,
  PeriodPreset,
  Responsible,
  ResultFilters,
  Unit,
  Divergence,
} from './types'

// --- routes (Stock-Count 07 §5) -----------------------------------------------------------------
// Every name is fixed here; each later spec registers its own route (D1).

/** The module (menu, breadcrumb); it opens the overview. */
export const STOCK_COUNT_ROUTE_NAME = 'contagem'
export const OVERVIEW_ROUTE_NAME = 'contagem-visao-geral'
export const NEW_COUNT_ROUTE_NAME = 'contagem-nova'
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
/** The cook's own screens (Stock-Count 57): his counts and one of his cards. */
export const MY_COUNTS_ROUTE_NAME = 'contagem-minhas'
export const COOK_CARD_ROUTE_NAME = 'contagem-minha-cartao'
/** The operational day turns at 4 a.m. (count decision 131), as the backend. */
export const OPERATIONAL_DAY_START_HOUR = 4
/** The longest period of the CMV, in days (Stock-Count 23). */
export const CMV_PERIOD_MAX_DAYS = 366
/** The lots of the production feature (F09 "Ver lote", searched by the code). */
export const LOTS_ROUTE_NAME = 'producao-lotes'

// --- lists --------------------------------------------------------------------------------------

export const PAGE_SIZE = 20
/** The name of a count: 1 to 80 characters (decision 188). */
export const COUNT_NAME_MAX = 80
/** The add items dialog reads one page of up to 100 items (§9.4). */
export const ITEM_SEARCH_SIZE = 100
export const ITEM_SEARCH_MIN = 2
/** Execution limits of the API (Stock-Count 04). */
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
/** One page of the cook's counts, with no pagination on the screen (Stock-Count 57 D3). */
export const COOK_LIST_PAGE_SIZE = 50
export const AUTOSAVE_DEBOUNCE_MS = 600
/** The measure mode of the phone (Stock-Count 70): its value in the URL (`?modo=`) and the wait for the saves on the way out. */
export const MEASURE_MODE = 'medicao'
export const SAVE_SETTLE_MS = 2500
/** The decisions of the review go to the server this long after the last change (Stock-Count 65). */
export const REVIEW_DRAFT_DEBOUNCE_MS = 800
/** The `:groupId` of an execution without groups: every item, no group filter (D9). */
export const ALL_ITEMS_GROUP = 'todos'
/** The previews wait for a pause in the changes (§8). */
export const PREVIEW_DEBOUNCE_MS = 400
export const SEARCH_MAX = 120
export const SEARCH_DEBOUNCE_MS = 300
/** The local day (Stock-Count 01: America/Sao_Paulo in the V1). */
export const TIME_ZONE = 'America/Sao_Paulo'

// --- cache --------------------------------------------------------------------------------------

/** Every key starts with 'stock-count': one invalidation of ['stock-count'] reaches every screen. */
export const stockCountKeys = {
  all: ['stock-count'] as const,
  overview: ['stock-count', 'overview'] as const,
  executions: (query: ExecutionsQuery) => ['stock-count', 'executions', 'list', query] as const,
  itemGroupOptions: ['stock-count', 'item-groups', 'options'] as const,
  responsibles: ['stock-count', 'responsibles'] as const,
  itemSearch: (query: ItemSearch) => ['stock-count', 'items', 'search', query] as const,
  cookExecutions: ['stock-count', 'cook', 'executions'] as const,
  cookExecution: (id: string) => ['stock-count', 'cook', 'executions', id] as const,
  execution: (id: string) => ['stock-count', 'executions', 'detail', id] as const,
  items: (id: string, query: ItemsQuery) => ['stock-count', 'executions', 'detail', id, 'items', query] as const,
  allItems: (id: string) => ['stock-count', 'executions', 'detail', id, 'all-items'] as const,
  groupItems: (id: string, groupId: string) => ['stock-count', 'executions', 'detail', id, 'group-items', groupId] as const,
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
  previousCounts: (id: string) => ['stock-count', 'executions', 'detail', id, 'previous'] as const,
  cmvCycles: (start: string, end: string) => ['stock-count', 'cmv', start, end] as const,
  cycle: (executionId: string) => ['stock-count', 'cmv', 'cycle', executionId] as const,
  resultItems: (id: string, divergence: Divergence) => ['stock-count', 'executions', 'detail', id, 'result-all', divergence] as const,
  selectionPreview: (body: SelectionBody | null) => ['stock-count', 'executions', 'preview', body] as const,
}

// --- labels and tones (§9.1) --------------------------------------------------------------------

/** Index 0 = Sunday, as Date.getDay(); ISO weekdays (1 = Monday, 7 = Sunday) go through % 7. */
export const WEEKDAY_SHORT = ['Dom', 'Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb'] as const

export const EXECUTION_STATUS_BADGES: Record<ExecutionStatus, { label: string; tone: BadgeTone }> = {
  draft: { label: 'Rascunho', tone: 'neutral' },
  in_progress: { label: 'Em andamento', tone: 'brand' },
  awaiting_validation: { label: 'Aguardando validação', tone: 'amber' },
  completed: { label: 'Concluída', tone: 'success' },
  cancelled: { label: 'Cancelada', tone: 'danger' },
}

// --- filter options (§9.3, proposed texts: D6) ---------------------------------------------------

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

/** "Tipo" of the add items dialog (§9.4) and the badge of each item. */
export const ITEM_TYPE_LABELS: Record<ItemTypeFilter, string> = { raw: 'Comprado', resale: 'Revenda', semi_prepared: 'Produzido' }
export const ITEM_TYPE_TONES: Record<ItemTypeFilter, BadgeTone> = { raw: 'neutral', resale: 'info', semi_prepared: 'violet' }
export const ITEM_TYPE_OPTIONS: SelectOption[] = [
  { value: null, label: 'Tipo' },
  ...(Object.entries(ITEM_TYPE_LABELS) as [ItemTypeFilter, string][]).map(([value, label]) => ({ value, label })),
]


/** The role of a member beside his name in the selectors of responsible (Stock-Count 54, Revisão 1). */
export const RESPONSIBLE_ROLE_LABELS: Record<Responsible['role'], string> = { admin: 'Administrador', stockist: 'Estoquista', cook: 'Cozinheiro' }

// --- the new count (Stock-Count 09 and 55) ---

export const MODALITY_LABELS: Record<Modality, string> = { blind: 'Cega', open: 'Aberta' }

// --- progress and measurement (Stock-Count 10) -----------------------------------------------------

/** The units a quantity can be typed in, by the base unit of the item (no conversion across bases). */
export const UNITS_BY_BASE: Record<BaseUnit, Unit[]> = { g: ['kg', 'g'], ml: ['l', 'ml'], un: ['un'] }
/** Base units per unit: kg and l are 1000 g and 1000 ml. */
export const UNIT_FACTORS: Record<Unit, string> = { kg: '1000', g: '1', l: '1000', ml: '1', un: '1' }
/** One tap of "−" or "+" in the measure mode (Stock-Count 70 §6.2). */
export const QUICK_STEPS: Record<Unit, string> = { kg: '0.1', g: '50', l: '0.1', ml: '50', un: '1' }
export const UNIT_LABELS: Record<Unit, string> = { kg: 'kg', g: 'g', l: 'L', ml: 'ml', un: 'un' }

export const ITEM_STATUS_BADGES: Record<ItemBadge, { label: string; tone: BadgeTone }> = {
  counted: { label: 'Contado', tone: 'success' },
  pending: { label: 'Pendente', tone: 'neutral' },
  zero: { label: 'Zero informado', tone: 'amber' },
  excluded: { label: 'Excluído', tone: 'neutral' },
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
/** Where the reasons of a cycle without CMV % are solved (Stock-Count 61 §7). */
export const SALES_POSTING_ROUTE_NAME = 'vendas-lancamento'
export const SALES_HISTORY_ROUTE_NAME = 'vendas-historico'
export const CLOSED_DAYS_QUERY = { abrir: 'dias-sem-vendas' } as const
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
  // The color of the dashed marker the legend has without comparison (Stock-Count 61)
  sales: { fill: 'fill-indigo-500', marker: 'bg-indigo-500' },
}

// --- the bars of the count report (Stock-Count 67 D3) ----------------------------------------------

export type ReportBarTone = 'shortage' | 'surplus' | 'real' | 'estimated' | 'losses'

/** Orange and blue tell a shortage from a surplus for every color vision, without the red and green of a
 * verdict; consumption and losses keep the colors of the rings. The label and the value are always text. */
export const REPORT_BAR_CLASSES: Record<ReportBarTone, string> = {
  shortage: 'bg-orange-600',
  surplus: 'bg-sky-600',
  real: 'bg-teal-600',
  estimated: 'bg-slate-400',
  losses: 'bg-rose-600',
}
