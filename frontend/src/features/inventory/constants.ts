import type { CategoryFilters, InventoryFilters, StockLevel, Unit, ValuationMethod } from './types'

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
