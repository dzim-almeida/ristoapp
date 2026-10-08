import type { z } from 'zod'

import type {
  categoryFormSchema,
  categoryOptionSchema,
  categoryRefSchema,
  categorySchema,
  suggestedCategoriesSchema,
} from './schemas/category.schema'
import type { stockLevelFilterSchema, stockLevelSchema, unitSchema, valuationMethodSchema } from './schemas/common.schema'
import type { itemListSchema, itemsSummarySchema } from './schemas/item.schema'

export type Unit = z.infer<typeof unitSchema>
export type ValuationMethod = z.infer<typeof valuationMethodSchema>
export type StockLevel = z.infer<typeof stockLevelSchema>
export type StockLevelFilter = z.infer<typeof stockLevelFilterSchema>
export type CategoryRef = z.infer<typeof categoryRefSchema>
export type CategoryOption = z.infer<typeof categoryOptionSchema>
export type ItemListEntry = z.infer<typeof itemListSchema>
export type ItemsSummary = z.infer<typeof itemsSummarySchema>

export type ItemStatusFilter = 'active' | 'inactive' | 'all'

export interface InventoryFilters {
  /** '' = no search */
  search: string
  categoryId: string | null
  status: ItemStatusFilter
  level: StockLevelFilter | null
  page: number
}

// Same shape as the team list: features do not import each other (frontend rule §3)
export interface PaginationMeta {
  page: number
  page_size: number
  total_items: number
  total_pages: number
}

export interface Paginated<T> {
  data: T[]
  meta: PaginationMeta
}

/** Actions of a row of the item table (Inventory 05 §10). */
export type ItemAction = { kind: 'deactivate' } | { kind: 'reactivate' }

// --- categories (Inventory 06) -------------------------------------------------------------

export type Category = z.infer<typeof categorySchema>
export type SuggestedCategories = z.infer<typeof suggestedCategoriesSchema>
export type CategoryFormValues = z.input<typeof categoryFormSchema>

export interface CategoryFilters {
  /** '' = no search */
  search: string
  /** null = every category (the API default) */
  status: 'active' | 'inactive' | null
  page: number
}

/** Actions of a row of the category table (Inventory 06 §9.3). */
export type CategoryAction =
  | { kind: 'rename' }
  | { kind: 'deactivate' }
  | { kind: 'reactivate' }
  | { kind: 'delete' }
