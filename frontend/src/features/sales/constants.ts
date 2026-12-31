import type { SelectOption } from '@/shared/components'

import type {
  PeriodPreset,
  PostingMode,
  PostingPeriod,
  PostingsQuery,
  Rhythm,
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
/** The old shortfalls screen: only a redirect to the history now (Sales 21 D3). */
export const SHORTFALLS_ROUTE_NAME = 'vendas-divergencias'
/** The history notice the redirect asks for (`?aviso=divergencias`). */
export const NOTICE_QUERY = 'aviso'
export const SHORTFALLS_NOTICE = 'divergencias'
/** `?abrir=dias-sem-vendas` opens the dialog of the days without sales (Sales 29 §5; the count arrives by it). */
export const OPEN_QUERY = 'abrir'
export const OPEN_CLOSED_DAYS = 'dias-sem-vendas'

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
  closedDays: ['sales', 'closed-days'] as const,
}
/** The count reads the sales: written as text, a feature never imports another. */
export const STOCK_COUNT_KEY = ['stock-count'] as const

// --- history ------------------------------------------------------------------------------------

export const POSTINGS_PAGE_SIZE = 20
export const SEARCH_MAX = 120
export const SEARCH_DEBOUNCE_MS = 300

export const STATUS_OPTIONS: SelectOption[] = [
  { value: null, label: 'Todas as situações' },
  { value: 'confirmed', label: 'Confirmado' },
  { value: 'reversed', label: 'Cancelado' },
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
export const PERIOD_MAX_DAYS = 92

// --- pairing (Sales 12) ------------------------------------------------------------------------------

export const PAIRING_PAGE_SIZE = 20
export const OPTIONS_STALE_MS = 30_000

// --- manual entry (Sales 13) ---------------------------------------------------------------------

/** The mode of the new posting lives in `?modo=` (D1); absent means the import. */
export const MODE_QUERY = 'modo'
export const MODE_OPTIONS: { value: PostingMode; label: string }[] = [
  { value: 'arquivo', label: 'Relatório do caixa' },
  { value: 'manual', label: 'Registro manual' },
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

export const CONSUMPTION_PAGE_SIZE = 20
export const COVERAGE_HINT = 'Produtos em Ignorar, como contadores e marcadores, ficam fora do consumo esperado e do faturamento com ficha ou revenda.'
export const PREVIEW_FAILED = 'Não foi possível calcular o consumo esperado. Nada foi gravado.'
/** The one-page posting (Sales 37 §9). */
export const CONFIRM_NO_ANSWER =
  'Não recebemos a resposta. O lançamento pode ter sido gravado: confira em Vendas antes de lançar de novo.'
export const PRODUCT_LINK_CHANGED = 'A ligação de um produto mudou. Confira os produtos a ligar.'
export const OVERLAP_CHANGED_AGAIN = 'Um dos lançamentos repetidos mudou. Confira de novo.'
/** The new review waits after a change (Sales 37 §7.2). */
export const PREVIEW_DEBOUNCE_MS = 500
/** `?de=` and `?ate=` fill the period (Sales 37 §5). */
export const FROM_QUERY = 'de'
export const TO_QUERY = 'ate'
export const CONFIRM_FAILED = 'Não foi possível lançar. Nada foi gravado. Tente de novo.'
export const POSTING_FAILED = 'Não foi possível carregar o lançamento.'
export const POSTING_GONE = 'Lançamento não encontrado.'
/** The recipe sheet: written as text, a feature never imports another (Sales 36 §5). */
export const RECIPE_ROUTE_NAME = 'ficha-tecnica'
/** The inventory item detail: written as text, a feature never imports another (D5). */
export const STOCK_ITEM_ROUTE_NAME = 'estoque-insumo'
/** The kind filter of the review and of the result (Sales 21 §9). */
export const KIND_OPTIONS: SelectOption[] = [
  { value: null, label: 'Todos os tipos' },
  { value: 'raw', label: 'Comprado' },
  { value: 'semi_prepared', label: 'Produzido' },
  { value: 'resale', label: 'Revenda' },
]

// --- cancellation (Sales 21) ------------------------------------------------------------------------

export const REVERSE_FAILED = 'Não foi possível cancelar o lançamento. Nada foi alterado.'
export const ALREADY_REVERSED = 'Este lançamento já foi cancelado.'
export const SHORTFALLS_GONE = 'As divergências não existem mais: as vendas só comparam com a contagem.'
export const POSTINGS_EMPTY = 'Nenhum lançamento ainda. Lance as vendas do caixa para a contagem comparar o consumo.'

// --- days without sales and repeated periods (Sales 29) --------------------------------------------

/** The list shows the last year, both ends counted: the most the API returns at once. */
export const CLOSED_DAYS_SHOWN_DAYS = 366
export const CLOSED_DAYS_FAILED = 'Não foi possível carregar os dias sem vendas.'
export const CLOSED_DAYS_SAVE_FAILED = 'Não foi possível salvar. Tente de novo.'
export const OVERLAP_CHANGED = 'Um dos lançamentos repetidos mudou. Calcule a conferência de novo.'
// Also the confirmation of the revenue (Sales 32 §9)
export const POSTING_CHANGED = 'O lançamento mudou. Os dados foram atualizados.'
export const CONFIRMATION_FAILED = 'Não foi possível confirmar. Tente de novo.'
