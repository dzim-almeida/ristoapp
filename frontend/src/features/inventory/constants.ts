import type { BaseUnit, CategoryFilters, InventoryFilters, StockLevel, Unit, ValuationMethod } from './types'

export const INVENTORY_PAGE_SIZE = 20

/** The API accepts searches of up to 120 characters (Inventory 03 §4.1). */
export const SEARCH_MAX = 120

/** Pause after the last key before the search reaches the URL (as Team 04 §8.3). */
export const SEARCH_DEBOUNCE_MS = 300

/** How long the success notice stays (as Team 04 §10.3). */
export const NOTICE_MS = 6000

/** Category options change little and serve the list and the registration (Inventory 07). */
export const CATEGORY_OPTIONS_STALE_MS = 60_000

export const inventoryKeys = {
  all: ['inventory'] as const,
  items: (filters: InventoryFilters) => ['inventory', 'items', filters] as const,
  summary: ['inventory', 'summary'] as const,
  categoryOptions: ['inventory', 'category-options'] as const,
  categories: (filters: CategoryFilters) => ['inventory', 'categories', filters] as const,
  similar: (normalizedName: string, excludeItemId: string | null) =>
    ['inventory', 'similar', normalizedName, excludeItemId] as const,
  item: (itemId: string) => ['inventory', 'item', itemId] as const,
  history: (itemId: string, page: number) => ['inventory', 'item', itemId, 'history', page] as const,
}

export const ITEM_GONE_NOTICE = 'Este insumo não existe mais. A lista foi atualizada.'

/** Units as shown on screen: liters with a capital L (decision 9). */
export const UNIT_LABELS: Record<Unit, string> = { kg: 'kg', g: 'g', l: 'L', ml: 'ml', un: 'un' }

export const STOCK_LEVEL_LABELS: Record<StockLevel, string> = {
  out_of_stock: 'Sem estoque',
  critical: 'Crítico',
  low: 'Baixo',
  ideal: 'Ideal',
  excess: 'Excesso',
}

/** Label of the cost line under the stock value (decision 21). */
export const VALUATION_COST_LABELS: Record<ValuationMethod, string> = {
  moving_average: 'Custo médio',
  last_purchase: 'Última compra',
}

export const CATEGORIES_PAGE_SIZE = 20

export const CATEGORY_GONE_NOTICE = 'Esta categoria não existe mais. A lista foi atualizada.'

// --- item registration (Inventory 07 §7.1) ---------------------------------------------------

export const UNIT_OPTIONS: { value: Unit; label: string }[] = [
  { value: 'kg', label: 'Quilograma (kg)' },
  { value: 'g', label: 'Grama (g)' },
  { value: 'l', label: 'Litro (L)' },
  { value: 'ml', label: 'Mililitro (ml)' },
  { value: 'un', label: 'Unidade (un)' },
]

/** Mirror of units.py (Inventory 02 §6.3): base unit and factor of each unit, as decimal text. */
export const UNIT_TO_BASE: Record<Unit, { base: BaseUnit; factor: string }> = {
  kg: { base: 'g', factor: '1000' },
  g: { base: 'g', factor: '1' },
  l: { base: 'ml', factor: '1000' },
  ml: { base: 'ml', factor: '1' },
  un: { base: 'un', factor: '1' },
}

export const BASE_UNIT_LABELS: Record<BaseUnit, string> = { g: 'Gramas (g)', ml: 'Mililitros (ml)', un: 'Unidades (un)' }

/** Mirror of the API limits (Inventory 02 §4.2): change both. */
export const ITEM_LIMITS = {
  nameMax: 120,
  skuMax: 40,
  descriptionMax: 1000,
  packageNameMax: 60,
  packagesMax: 20,
  quantityMax: '999999.999',
  factorMax: '99999.999',
  totalValueMax: '99999999.99',
  unitPriceMax: '99999.9999',
} as const

/** Screen order: the first field with an error gets the focus. */
export const ITEM_FORM_FIELD_ORDER = [
  'name',
  'sku',
  'description',
  'categoryId',
  'unit',
  'valuationMethod',
  'initialQuantity',
  'initialUnit',
  'initialCost',
  'minStock',
  'maxStock',
  'packages',
] as const

export const STOCK_LEVELS_HINT = 'Crítico com saldo até 50% do mínimo; Baixo abaixo do mínimo.'
export const DRAINED_WEIGHT_HINT =
  'Conserva: informe o peso que a cozinha aproveita (peso drenado), não o peso bruto da lata.'

/** Pause after the last key before the similar names are asked (Inventory 07 §8.3). */
export const SIMILAR_DEBOUNCE_MS = 300
export const SIMILAR_STALE_MS = 30_000
export const SIMILAR_MIN_LENGTH = 3

// --- item detail (Inventory 08) --------------------------------------------------------------

/** The history is a section of the page, not the whole screen (D5). */
export const HISTORY_PAGE_SIZE = 10

export const UNIT_CHANGE_HINT = 'Para mudar de grandeza (por exemplo, de kg para unidades), use Ações › Trocar unidade base.'
export const FACTOR_CHANGE_HINT = 'O novo fator vale para os próximos lançamentos. Os lançamentos já feitos mantêm o fator antigo.'
export const VALUATION_ADMIN_HINT = 'Só um administrador pode trocar a regra de valoração.'
export const MOVEMENTS_ONLY_DEACTIVATE = 'Insumos com movimentações só podem ser inativados.'
export const PACKAGE_GONE_NOTICE = 'Esta embalagem não existe mais.'
