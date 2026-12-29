import type { BadgeTone } from '@/shared/components'

import type { PurchaseFilters, PurchaseListFilters, SupplierFilters } from './types'

export const SUPPLIERS_PAGE_SIZE = 20
export const PURCHASES_PAGE_SIZE = 20
export const PURCHASE_LISTS_PAGE_SIZE = 20
export const PURCHASE_ITEM_SEARCH_MIN_LENGTH = 2
export const PURCHASE_ITEM_OPTIONS_LIMIT = 20 // mirror of the API
export const PURCHASE_FORM_FIELD_ORDER = ['name', 'description', 'lines'] as const // to focus the first error
/** Copy of movements/constants.ts (UNITS_BY_BASE): a feature does not import another (Purchasing 06 D10). */
export const UNITS_BY_BASE = {
  g: [
    { value: 'kg', label: 'Quilograma (kg)' },
    { value: 'g', label: 'Grama (g)' },
  ],
  ml: [
    { value: 'l', label: 'Litro (L)' },
    { value: 'ml', label: 'Mililitro (ml)' },
  ],
  un: [{ value: 'un', label: 'Unidade (un)' }],
} as const
export const UNIT_RATIO_TO_BASE = { kg: '1000', g: '1', l: '1000', ml: '1', un: '1' } as const
export const PURCHASE_NOT_DRAFT_NOTICE = 'Esta compra já foi feita. Os insumos não podem mais ser alterados.'
export const PURCHASE_PLACED_NOTICE = 'Compra feita. Agora é só receber as entregas de cada fornecedor.'
export const DELIVERY_MODAL_SCROLL_ROWS = 6 // frame 04: about 6 rows, header and total fixed
export const DELIVERY_SAVED_NOTICE = 'Entrega registrada. Os insumos recebidos entraram no estoque.'
export const PURCHASE_COMPLETED_NOTICE = 'Entrega registrada. Todos os insumos foram recebidos e a compra foi concluída.'
export const PURCHASE_NOT_PLACED_NOTICE = 'Esta compra não está mais aguardando recebimento.'
export const NO_SUPPLIER_ORDER_HINT = 'Insumos da compra sem fornecedor definido'
export const PURCHASE_CLOSED_NOTICE = 'Compra concluída.'
export const PURCHASE_CANCELLED_NOTICE = 'Compra cancelada.'
export const RECEIPT_CANCELLED_NOTICE = 'Recebimento cancelado. A entrada foi estornada no estoque.'
export const RECEIPT_CORRECTED_NOTICE = 'Recebimento corrigido.'
export const CANCEL_PURCHASE_BLOCKED_HINT = 'Cancele os recebimentos antes de cancelar a compra.'
export const CLOSE_REASON_PLACEHOLDER = 'Ex.: fornecedor sem estoque; compramos em outro lugar' // frame 06
export const PURCHASE_DISCARDED_NOTICE = 'Rascunho descartado.'
export const DRAFT_SAVED_NOTICE = 'Rascunho salvo.'
export const SEARCH_DEBOUNCE_MS = 300
export const RECOMMENDATIONS_COLLAPSED = 4 // rows shown before "Ver todas as N" (frame 01)
/** Fixed columns of the suggestions (item, stock, daily use, forecast, button): the header and every row share them, so the values keep their place. */
/** Fixed columns of the delivery lines (item, quantity, value, situation): the header and every row share them. */
export const DELIVERY_COLUMNS = 'grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)_minmax(0,1fr)_7.5rem]'
export const RECOMMENDATION_COLUMNS = 'grid-cols-[minmax(0,1fr)_7rem_8.5rem_13rem_6.5rem]'
export const RECOMMENDATIONS_STALE_MS = 5 * 60_000 // the list changes only with counts and entries

export const PURCHASE_STATUS_BADGES = {
  draft: { label: 'Rascunho', tone: 'neutral' },
  placed: { label: 'Feita', tone: 'neutral' },
  receiving: { label: 'Recebendo', tone: 'info' }, // placed with something received (decision 12)
  completed: { label: 'Concluída', tone: 'success' },
  cancelled: { label: 'Cancelada', tone: 'danger' },
} as const satisfies Record<string, { label: string; tone: BadgeTone }>

export const PURCHASE_TAB_OPTIONS = [
  { value: 'purchases', label: 'Compras' },
  { value: 'drafts', label: 'Rascunhos' },
] as const

export const PURCHASE_STATUS_FILTER_OPTIONS = [
  { value: 'all', label: 'Todas as situações' },
  { value: 'placed', label: 'Feitas' },
  { value: 'completed', label: 'Concluídas' },
  { value: 'cancelled', label: 'Canceladas' },
] as const

export const PURCHASE_PERIOD_OPTIONS = [
  { value: 'todo', label: 'Todo o período' },
  { value: 'hoje', label: 'Hoje' },
  { value: '7-dias', label: 'Últimos 7 dias' },
  { value: 'mes', label: 'Este mês' },
  { value: 'personalizado', label: 'Personalizado' },
] as const

/** Every write invalidates `purchasingKeys.all` (Purchasing 02 to 04 reuse these keys). */
export const purchasingKeys = {
  all: ['purchasing'] as const,
  suppliers: (filters: SupplierFilters) => ['purchasing', 'suppliers', filters] as const,
  purchases: (filters: PurchaseFilters) => ['purchasing', 'purchases', filters] as const,
  purchasesSummary: () => ['purchasing', 'purchases-summary'] as const, // Purchasing 18
  supplierOptions: () => ['purchasing', 'supplier-options'] as const, // Purchasing 18
  purchase: (purchaseId: string) => ['purchasing', 'purchase', purchaseId] as const,
  priceAnalysis: (purchaseId: string) => ['purchasing', 'price-analysis', purchaseId] as const, // Purchasing 19
  purchaseLists: (filters: PurchaseListFilters) => ['purchasing', 'purchase-lists', filters] as const, // Purchasing 14
  purchaseList: (listId: string) => ['purchasing', 'purchase-list', listId] as const, // Purchasing 14
  purchaseItemOptions: (search: string) => ['purchasing', 'purchase-item-options', search] as const, // Purchasing 06
  itemSuppliers: (itemId: string) => ['purchasing', 'item-suppliers', itemId] as const, // Purchasing 06
  recommendations: () => ['purchasing', 'recommendations'] as const, // Purchasing 07
  itemPackages: (itemId: string) => ['purchasing', 'item-packages', itemId] as const, // Purchasing 07
  supplier: (supplierId: string) => ['purchasing', 'supplier', supplierId] as const,
  supplierItems: (supplierId: string, page: number) => ['purchasing', 'supplier', supplierId, 'items', page] as const,
  /** Every page of the links of a supplier: the prefix a save invalidates. */
  supplierItemsOf: (supplierId: string) => ['purchasing', 'supplier', supplierId, 'items'] as const,
  /** Every search of the "Vincular insumo" field of a supplier. */
  itemOptionsOf: (supplierId: string) => ['purchasing', 'supplier', supplierId, 'item-options'] as const,
  itemOptions: (supplierId: string, search: string) =>
    ['purchasing', 'supplier', supplierId, 'item-options', search] as const,
}

export const SUPPLIER_FORM_FIELD_ORDER = ['name', 'description', 'vendors'] as const // screen order, to focus the first error
export const SUPPLIER_CREATED_NOTICE = 'Fornecedor cadastrado. Agora vincule os insumos e informe o preço de cada um.'

export const SUPPLIER_SAVED_NOTICE = 'Alterações salvas.'
export const NOTICE_MS = 6000

export const SUPPLIER_ITEMS_PAGE_SIZE = 10
export const SUPPLIER_SAVE_ITEM_CHANGES_MAX = 100 // mirror of the API: operations per save
export const SUPPLIERS_PER_ITEM_MAX = 20 // mirror of the API
export const ITEM_SEARCH_MIN_LENGTH = 2
export const ITEM_OPTIONS_LIMIT = 20 // mirror of the API
export const PRICE_SOURCE_LABELS = {
  manual: 'Manual',
  entry: 'Entrada',
  reversal: 'Estorno',
  base_unit_change: 'Unidade alterada',
} as const
export const UNIT_LABELS = { kg: 'kg', g: 'g', l: 'L', ml: 'ml', un: 'un' } as const

// --- purchase lists (Purchasing 15) -------------------------------------------------------------
/** Copy of stock-count WEEKDAY_SHORT: a feature does not import another. Index 0 = Sunday (Date.getDay(); ISO 7 goes through % 7). */
export const WEEKDAY_SHORT = ['Dom', 'Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb'] as const
export const FREQUENCY_LABELS = { daily: 'Diária', weekly: 'Semanal', biweekly: 'Quinzenal', monthly: 'Mensal' } as const
export const PURCHASE_LIST_STATUS_BADGES = {
  active: { label: 'Ativa', tone: 'success' },
  inactive: { label: 'Inativa', tone: 'neutral' },
} as const satisfies Record<string, { label: string; tone: BadgeTone }>
export const DUE_TODAY_BADGE = { label: 'Para hoje', tone: 'brand' } as const satisfies { label: string; tone: BadgeTone }
export const PURCHASE_LIST_STATUS_FILTER_OPTIONS = [
  { value: 'all', label: 'Todas as situações' },
  { value: 'active', label: 'Ativas' },
  { value: 'inactive', label: 'Inativas' },
] as const
export const LIST_PROBLEM_LABELS = {
  item_inactive: 'Insumo inativo: não entra na compra',
  supplier_unavailable: 'Fornecedor inativo: entra sem fornecedor', // inactive supplier (frame text)
  supplier_unlinked: 'Fornecedor desvinculado: entra sem fornecedor', // proposal: same problem, supplier still active
} as const
export const SUPPLIER_SOURCE_LABELS = {
  last_purchase: 'da última compra',
  lowest_price: 'menor preço vinculado',
  only_link: 'único fornecedor vinculado', // proposal (the frame shows only the first two)
} as const
export const LIST_QUANTITY_HINT = 'A quantidade de cada insumo é informada na hora da compra.'
export const LISTS_SUBTITLE = 'Guarde os insumos que você compra sempre e monte a compra a partir da lista.'


// --- Purchase list form (Purchasing 16) ---------------------------------------------------------

export const FREQUENCY_OPTIONS = [
  { value: 'daily', label: 'Diária' },
  { value: 'weekly', label: 'Semanal' },
  { value: 'biweekly', label: 'Quinzenal' },
  { value: 'monthly', label: 'Mensal' },
] as const
/** Chips from Monday, as the frame; the value is the ISO weekday. */
export const LIST_WEEKDAY_CHIPS = [1, 2, 3, 4, 5, 6, 7].map((weekday) => ({ value: String(weekday), label: WEEKDAY_SHORT[weekday % 7]! }))
export const MONTH_DAY_OPTIONS = Array.from({ length: 31 }, (_, index) => ({ value: String(index + 1), label: String(index + 1) }))
export const PURCHASE_LIST_STATUS_OPTIONS = [
  { value: 'active', label: 'Ativa' },
  { value: 'inactive', label: 'Inativa' },
] as const
/** The order the screen shows the fields in: the first one with an error takes the focus. */
export const PURCHASE_LIST_FORM_FIELD_ORDER = ['name', 'description', 'weekdays', 'monthDay', 'startsOn', 'items'] as const
/** Purchasing 10 D4: the only time zone of the lists. */
export const LIST_TIMEZONE = 'America/Sao_Paulo'
/** Mirror of the backend horizon to find the next dates (a monthly list always has one in 31 days). */
export const CALENDAR_LOOKAHEAD_DAYS = 400
export const BIWEEKLY_DAYS = 14
export const PURCHASE_LIST_SAVED_NOTICE = 'Lista de compra salva.'
export const PURCHASE_LIST_UPDATED_NOTICE = 'Alterações salvas.'
export const PURCHASE_LIST_DELETED_NOTICE = 'Lista excluída.'
export const PURCHASE_LIST_GONE_NOTICE = 'Esta lista já tinha sido excluída.'
export const PURCHASE_LIST_ITEMS_REVIEW_NOTICE = 'Revise os insumos marcados.'

// --- a purchase made from a list (Purchasing 17 §8.1) ---------------------------------------------
export const FROM_LIST_UNSAVED = (name: string): string => `Criada a partir da lista ${name} · ainda não salva`
export const FROM_LIST_CODE = (code: string, name: string): string => `${code} · da lista ${name}`
export const BLANK_QUANTITY_TEXT = (count: number): string => `${count} com quantidade zerada`
export const LIST_ITEMS_LEFT_OUT = (count: number): string =>
  count === 1 ? '1 insumo inativo da lista ficou de fora da compra.' : `${count} insumos inativos da lista ficaram de fora da compra.`
export const LIST_GONE_ON_SAVE = 'A lista de origem foi excluída. Salve de novo para guardar a compra sem a origem.'

// --- Visão Geral of the purchases (Purchasing 18 §8.1) -------------------------------------------------
export const SUPPLIER_OPTIONS_PAGE_SIZE = 100 // the API maximum (D5)
export const SUMMARY_STALE_MS = 60_000
export const SUPPLIER_OPTIONS_STALE_MS = 5 * 60_000
export const PURCHASE_ROW_ACTION_LABELS = {
  open: 'Abrir compra',
  receive: 'Receber entrega',
  analysis: 'Análise de preços',
  discard: 'Descartar rascunho',
  cancel: 'Cancelar compra',
} as const
export const SUMMARY_ERROR_TEXT = 'Não foi possível carregar os números do mês.'
export const SUPPLIER_OPTIONS_ERROR_TEXT = 'Não foi possível carregar os fornecedores.'
export const DRAFT_ALREADY_PLACED_NOTICE = 'Esta compra já foi feita.'
export const DRAFT_ALREADY_GONE_NOTICE = 'Este rascunho já tinha sido descartado.'

/** The view switch of a completed purchase, bound to `?vista` (Purchasing 19 §5). */
export const PURCHASE_VIEW_OPTIONS = [
  { value: 'deliveries', label: 'Entregas' },
  { value: 'analysis', label: 'Análise de preços' },
] as const
export const PURCHASE_VIEW_LEGEND = 'Visão da compra'
export const ANALYSIS_VIEW_QUERY = 'analise'
export const ANALYSIS_NAMES_MAX = 2 // up to two items by name in "o resto da diferença"; more become "N insumos"
export const ANALYSIS_ERROR_TEXT = 'Não foi possível carregar a análise de preços.'
export const NO_SUPPLIER_LABEL = 'Sem fornecedor'
