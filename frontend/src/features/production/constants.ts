import type {
  CancelKind,
  DayPeriod,
  LotsFilters,
  LossCategory,
  LossCause,
  OrderLinePayload,
  OrdersQuery,
  PeriodPreset,
  Unit,
} from './types'

/** Pause after the last key before the search reaches the URL (as the recipes). */
export const SEARCH_DEBOUNCE_MS = 300

/** How long the notice brought from the Nova Produção stays (as the inventory). */
export const NOTICE_MS = 6000

export const ORDERS_PAGE_SIZE = 20

/** The API accepts searches of up to 120 characters (Production 03 §4). */
export const ORDER_SEARCH_MAX = 120

// Every key starts with 'production'. After completing or cancelling, invalidate it and
// ['inventory'] too: lots and balances change (Production 04 §8)
export const productionKeys = {
  all: ['production'] as const,
  list: (query: OrdersQuery) => ['production', 'list', query] as const,
  summary: (day: DayPeriod) => ['production', 'summary', day] as const,
  order: (orderId: string) => ['production', 'order', orderId] as const,
  preview: (lines: OrderLinePayload[]) => ['production', 'preview', lines] as const,
  subRecipeSearch: (term: string) => ['production', 'sub-recipe-search', term] as const,
  recipe: (recipeId: string) => ['production', 'recipe', recipeId] as const,
  categoryOptions: ['production', 'category-options'] as const,
  itemCategoryOptions: ['production', 'item-category-options'] as const,
  /** "Validade a revisar" (admin, Production 21). */
  expiryAlerts: ['production', 'expiry-alerts'] as const,
}

// The lots are a resource of the inventory (Production 08 §8): invalidating ['inventory'] after a
// print or a discard reloads the item too
export const lotKeys = {
  all: ['inventory', 'lots'] as const,
  list: (filters: LotsFilters) => ['inventory', 'lots', 'list', filters] as const,
  summary: ['inventory', 'lots', 'summary'] as const,
  lot: (lotId: string) => ['inventory', 'lots', 'lot', lotId] as const,
  labels: (lotId: string) => ['inventory', 'lots', 'labels', lotId] as const,
  movements: (lotId: string, page: number) => ['inventory', 'lots', 'movements', lotId, page] as const,
  inputs: (lotId: string) => ['inventory', 'lots', 'inputs', lotId] as const,
  /** The readings of the lot: "Última leitura" of each label (Production 21 D6). */
  labelUses: (lotId: string) => ['inventory', 'lots', 'label-uses', lotId] as const,
}

/** The readings of a lot read at once: one page holds every label of an order (100). */
export const LOT_LABEL_USES_PAGE_SIZE = 100

export const LOTS_PAGE_SIZE = 20
export const LOT_MOVEMENTS_PAGE_SIZE = 20
/** The API accepts searches of up to 120 characters (Inventory 17). */
export const LOT_SEARCH_MAX = 120

/** The movements' options plus "Todo o período", the default (pending orders of any day). */
export const PERIOD_OPTIONS: { value: PeriodPreset; label: string }[] = [
  { value: 'todos', label: 'Todo o período' },
  { value: 'hoje', label: 'Hoje' },
  { value: '7-dias', label: 'Últimos 7 dias' },
  { value: 'mes', label: 'Este mês' },
  { value: 'personalizado', label: 'Personalizado' },
]

/** Units as shown on screen: liters with a capital L (as the inventory, decision 9). */
export const UNIT_LABELS: Record<Unit, string> = { kg: 'kg', g: 'g', l: 'L', ml: 'ml', un: 'un' }

// --- Nova Produção (Production 05) -----------------------------------------------------------

/** Recipes per opening, as the API (Production 01 D6). */
export const SELECTION_MAX = 20
/** From 2 letters on, as the other searches. */
export const RECIPE_SEARCH_MIN = 2
export const RECIPE_SEARCH_SIZE = 10
/** Typing a volume does not send one preview per key (Production 05 D4). */
export const PREVIEW_DEBOUNCE_MS = 400

/** "Usar primeiro" shows up to 3 lots (M02). */
export const USE_FIRST_MAX = 3

/** Roles shown as the "Responsável" (own labels: no import from features/team, as movements). */
export const ROLE_LABELS: Record<string, string> = { admin: 'Administrador', stockist: 'Estoquista', cook: 'Cozinheiro' }

// --- detail and closing (Production 06) -------------------------------------------------------

export const LOSS_CATEGORY_LABELS: Record<LossCategory, string> = {
  spoiled: 'Estragou',
  dropped: 'Queda ou quebra',
  contamination: 'Contaminação',
  prep_error: 'Erro de preparo',
  other: 'Outro',
  // Before Production 20: only in the history
  burn: 'Queima',
  weighing_error: 'Erro de Pesagem',
}
/** The causes the cancellation offers, in the order of the C08. */
export const LOSS_CAUSES: LossCause[] = ['spoiled', 'dropped', 'contamination', 'prep_error', 'other']
export const CANCEL_KIND_LABELS: Record<CancelKind, string> = { unused: 'Insumos não usados', loss: 'Houve perda' }

/** Above it, the completion asks for a confirmation (decision 14); compared in 2 places (D2). */
export const YIELD_WARNING_PERCENT = 20

/** The movements page, written as text: features do not import each other (D3). */
export const MOVEMENTS_ROUTE_NAME = 'movimentacoes'
/** The recipe of the order (decision 34). */
export const RECIPE_ROUTE_NAME = 'ficha-tecnica'
/** The recipe on the shared device, read only (Tech-spec 16). */
export const DEVICE_RECIPE_ROUTE_NAME = 'dispositivo-ficha'
