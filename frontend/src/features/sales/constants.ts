import type { SelectOption } from '@/shared/components'

import type {
  PeriodPreset,
  PostingMode,
  PostingPeriod,
  PostingsQuery,
  Rhythm,
  ShortfallsFilters,
  StockLevel,
} from './types'

// --- routes (Sales 10 §5) ------------------------------------------------------------------------
// Every name is fixed here; each later spec registers its own route (D1).

/** The module (menu, breadcrumb); it opens the history. */
export const SALES_ROUTE_NAME = 'vendas'
export const SALES_HISTORY_ROUTE_NAME = 'vendas-historico'
export const NEW_POSTING_ROUTE_NAME = 'vendas-novo'
export const PAIRING_ROUTE_NAME = 'vendas-pareamento'
export const REVIEW_ROUTE_NAME = 'vendas-conferencia'
/** Also written as text by the movements feature (Transactions 17). */
export const POSTING_ROUTE_NAME = 'vendas-lancamento'
export const SHORTFALLS_ROUTE_NAME = 'vendas-divergencias'

// --- cache --------------------------------------------------------------------------------------

/** Every key starts with 'sales': one invalidation of ['sales'] reaches every screen. */
export const salesKeys = {
  all: ['sales'] as const,
  list: (query: PostingsQuery) => ['sales', 'postings', 'list', query] as const,
  summary: (confirmedFrom: string | null) => ['sales', 'postings', 'summary', confirmedFrom] as const,
  status: ['sales', 'status'] as const,
  settings: ['sales', 'settings'] as const,
  periodCheck: (period: PostingPeriod | null) => ['sales', 'period-check', period] as const,
  options: (term: string) => ['sales', 'options', term] as const,
  posting: (id: string) => ['sales', 'posting', id] as const,
  shortfalls: (filters: ShortfallsFilters) => ['sales', 'shortfalls', filters] as const,
  shortfallsSummary: ['sales', 'shortfalls', 'summary'] as const,
}

// --- history ------------------------------------------------------------------------------------

export const POSTINGS_PAGE_SIZE = 20
export const SEARCH_MAX = 120
export const SEARCH_DEBOUNCE_MS = 300

export const STATUS_OPTIONS: SelectOption[] = [
  { value: null, label: 'Todas as situações' },
  { value: 'confirmed', label: 'Confirmado' },
  { value: 'reversed', label: 'Estornado' },
]

export const SOURCE_OPTIONS: SelectOption[] = [
  { value: null, label: 'Todas as origens' },
  { value: 'file', label: 'Arquivo (CSV ou Excel)' },
  { value: 'manual', label: 'Registro manual' },
]

export const PERIOD_OPTIONS: { value: PeriodPreset | null; label: string }[] = [
  { value: null, label: 'Todo o período' },
  { value: 'mes', label: 'Este mês' },
  { value: '30-dias', label: 'Últimos 30 dias' },
  { value: '90-dias', label: 'Últimos 90 dias' },
]

// --- rhythm (Sales 09; decision 30) ----------------------------------------------------------------

/**
 * "Avisa depois de N dias": the rhythm days plus the tolerance of the backend (1+1, 7+2, 30+5).
 * The colors say the risk of a stale balance: green, amber, red (user review 2026-11-20).
 */
export const RHYTHM_OPTIONS: {
  value: Rhythm
  label: string
  description: string
  warnAfterDays: number
  cardTone: 'success' | 'amber' | 'brand'
  badgeTone: 'success' | 'amber' | 'danger'
}[] = [
  { value: 'daily', label: 'Diário', description: 'Lanço as vendas todo dia', warnAfterDays: 2, cardTone: 'success', badgeTone: 'success' },
  { value: 'weekly', label: 'Semanal', description: 'Lanço as vendas toda semana', warnAfterDays: 9, cardTone: 'amber', badgeTone: 'amber' },
  { value: 'monthly', label: 'Mensal', description: 'Lanço as vendas todo mês', warnAfterDays: 35, cardTone: 'brand', badgeTone: 'danger' },
]

export const RHYTHM_LABELS: Record<Rhythm, string> = { daily: 'Diário', weekly: 'Semanal', monthly: 'Mensal' }

// --- upload (Sales 11) ----------------------------------------------------------------------------

/** The client waits 15 s by default: too short for a 5 MB file (D1). */
export const IMPORT_TIMEOUT_MS = 60_000
export const IMPORT_MAX_BYTES = 5 * 1024 * 1024
export const IMPORT_EXTENSIONS = ['.csv', '.xlsx']
export const PERIOD_CHECK_DEBOUNCE_MS = 300

// --- pairing (Sales 12) ------------------------------------------------------------------------------

export const PAIRING_PAGE_SIZE = 10
export const OPTIONS_STALE_MS = 30_000

// --- manual entry (Sales 13) ---------------------------------------------------------------------

/** The mode of the new posting lives in `?modo=` (D1); absent means the import. */
export const MODE_QUERY = 'modo'
export const MODE_OPTIONS: { value: PostingMode; label: string }[] = [
  { value: 'arquivo', label: 'Importar relatório do caixa' },
  { value: 'manual', label: 'Registrar manualmente' },
]
/** Shorter terms list the first options of each group (Sales 04 §5). */
export const MANUAL_SEARCH_MIN = 2
export const MANUAL_LINES_MAX = 200
/** The backend limit (MANUAL_QUANTITY_MAX), as text. */
export const MANUAL_QUANTITY_MAX = 999999.999
export const MANUAL_QUANTITY_PLACES = 3
export const PRODUCT_GROUP_LABELS = {
  recipe: 'Pratos',
  resale_item: 'Itens de revenda',
  unmarked: 'Insumos que ainda não são de revenda',
} as const
export const MARK_ERROR = 'Não foi possível marcar o insumo. Tente de novo.'
export const ITEM_GONE = 'Este insumo não existe mais.'

// --- review and result (Sales 14) --------------------------------------------------------------------

export const REVIEW_PAGE_SIZE = 6
export const POSTING_ITEMS_PAGE_SIZE = 6
export const COVERAGE_HINT = 'Produtos em Ignorar, como contadores e marcadores, não geram baixa e ficam fora da cobertura.'
export const PREVIEW_FAILED = 'Não foi possível calcular a conferência.'
export const CONFIRM_FAILED = 'Não foi possível confirmar o lançamento. Nada foi baixado.'
export const POSTING_FAILED = 'Não foi possível carregar o lançamento.'
export const POSTING_GONE = 'Lançamento não encontrado.'
/** The inventory item detail: written as text, a feature never imports another (D5). */
export const STOCK_ITEM_ROUTE_NAME = 'estoque-insumo'
/** Written in capitals by the badge (uppercase), as the other badges. */
export const LEVEL_LABELS: Record<StockLevel, string> = {
  out_of_stock: 'Sem estoque',
  critical: 'Crítico',
  low: 'Baixo',
  ideal: 'Ideal',
  excess: 'Excesso',
  pending_limits: 'Limites pendentes',
}

// --- shortfalls and reversal (Sales 15) ---------------------------------------------------------------

export const SHORTFALLS_PAGE_SIZE = 20
export const REASON_OPTIONS: SelectOption[] = [
  { value: null, label: 'Todos os motivos' },
  { value: 'NO_STOCK', label: 'Sem saldo' },
  { value: 'ONLY_EXPIRED', label: 'Só lote vencido' },
]
export const SHORTFALLS_HELP =
  '"Resolver" baixa a quantidade pendente do lançamento mais antigo para o mais novo, até onde o saldo atual cobrir, ao custo médio de hoje. Se o saldo não cobrir tudo, a diferença continua pendente.'
export const SHORTFALLS_FAILED = 'Não foi possível carregar as divergências.'
export const RESOLVE_FAILED = 'Não foi possível resolver a divergência.'
export const SHORTFALL_GONE = 'Esta divergência já foi resolvida.'
export const REVERSE_FAILED = 'Não foi possível estornar o lançamento. Nada foi alterado.'
export const ALREADY_REVERSED = 'Este lançamento já foi estornado.'
