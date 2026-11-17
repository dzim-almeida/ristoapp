import type {
  CancelKind,
  DayPeriod,
  LotsFilters,
  SeparationsFilters,
  LossCategory,
  OrderLinePayload,
  OrdersQuery,
  PeriodPreset,
  StockStatus,
  Unit,
} from './types'

/** Pause after the last key before the search reaches the URL (as the recipes). */
export const SEARCH_DEBOUNCE_MS = 300

/** How long the notice brought from the Nova Produção stays (as the inventory). */
export const NOTICE_MS = 6000

export const ORDERS_PAGE_SIZE = 20

/** The API accepts searches of up to 120 characters (Production 03 §4). */
export const ORDER_SEARCH_MAX = 120

// Every key starts with 'production'. After opening, completing or cancelling, invalidate it and
// ['inventory'] too: reservations and balances change (Production 04 §8)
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
}

export const separationKeys = {
  all: ['inventory', 'separations'] as const,
  list: (filters: SeparationsFilters) => ['inventory', 'separations', 'list', filters] as const,
  summary: ['inventory', 'separations', 'summary'] as const,
  unlottedItems: (search: string) => ['inventory', 'separations', 'unlotted-items', search] as const,
}

export const SEPARATIONS_PAGE_SIZE = 20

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

/** Badge of a stock status in a table and in the card of a recipe (decision 33, Production 05 D5). */
export const STOCK_STATUS_LABELS: Record<StockStatus, string> = {
  available: 'Disponível',
  partial: 'Parcial',
  missing: 'Em falta',
}
export const RECIPE_STATUS_LABELS: Record<StockStatus, string> = {
  available: 'Insumos validados em estoque',
  partial: 'Saldo parcial',
  missing: 'Insumos em falta',
}

/** Roles shown as the "Responsável" (own labels: no import from features/team, as movements). */
export const ROLE_LABELS: Record<string, string> = { admin: 'Administrador', stockist: 'Estoquista', cook: 'Cozinheiro' }

// --- detail and closing (Production 06) -------------------------------------------------------

export const LOSS_CATEGORY_LABELS: Record<LossCategory, string> = {
  burn: 'Queima',
  contamination: 'Contaminação',
  weighing_error: 'Erro de Pesagem',
  other: 'Outro',
}
export const CANCEL_KIND_LABELS: Record<CancelKind, string> = { unused: 'Insumos não usados', loss: 'Houve perda' }

/** Above it, the completion asks for a confirmation (decision 14); compared in 2 places (D2). */
export const YIELD_WARNING_PERCENT = 20

/** The movements page, written as text: features do not import each other (D3). */
export const MOVEMENTS_ROUTE_NAME = 'movimentacoes'
/** The recipe of the order (decision 34). */
export const RECIPE_ROUTE_NAME = 'ficha-tecnica'
/** The recipe on the shared device, read only (Tech-spec 16). */
export const DEVICE_RECIPE_ROUTE_NAME = 'dispositivo-ficha'
