import { http } from '@/shared/api/client'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'

import { CATEGORIES_PAGE_SIZE, INVENTORY_PAGE_SIZE } from './constants'
import { categoryOptionSchema, categorySchema, suggestedCategoriesSchema } from './schemas/category.schema'
import { itemListSchema, itemsSummarySchema } from './schemas/item.schema'
import type {
  Category,
  CategoryFilters,
  CategoryOption,
  InventoryFilters,
  ItemListEntry,
  ItemsSummary,
  Paginated,
  SuggestedCategories,
} from './types'

const listEnvelope = paginatedEnvelope(itemListSchema)
const summaryEnvelope = successEnvelope(itemsSummarySchema)
const categoryOptionsEnvelope = successEnvelope(categoryOptionSchema.array())
const categoryEnvelope = successEnvelope(categorySchema)
const categoryListEnvelope = paginatedEnvelope(categorySchema)
const suggestedEnvelope = successEnvelope(suggestedCategoriesSchema)

/** Only the filled filters go to the API; with a level, the most critical comes first (D1). */
export function toListParams(filters: InventoryFilters): Record<string, string | number> {
  const params: Record<string, string | number> = { page: filters.page, page_size: INVENTORY_PAGE_SIZE }
  const search = filters.search.trim()
  if (search) params.search = search
  if (filters.categoryId) params.category_id = filters.categoryId
  if (filters.status !== 'active') params.status = filters.status
  if (filters.level) {
    params.stock_level = filters.level
    params.sort = 'stock_level'
  }
  return params
}

// The id is a validated UUID; encoded anyway, by habit
export const itemUrl = (itemId: string) => `/inventory/items/${encodeURIComponent(itemId)}`
const categoryUrl = (categoryId: string) => `/inventory/categories/${encodeURIComponent(categoryId)}`

function toCategoryParams(filters: CategoryFilters): Record<string, string | number> {
  const params: Record<string, string | number> = { page: filters.page, page_size: CATEGORIES_PAGE_SIZE }
  const search = filters.search.trim()
  if (search) params.search = search
  if (filters.status) params.status = filters.status
  return params
}

export const inventoryService = {
  async listItems(filters: InventoryFilters): Promise<Paginated<ItemListEntry>> {
    const { data } = await http.get<unknown>('/inventory/items', { params: toListParams(filters) })
    const parsed = listEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  async getSummary(): Promise<ItemsSummary> {
    const { data } = await http.get<unknown>('/inventory/items/summary')
    return summaryEnvelope.parse(data).data
  },

  async listCategoryOptions(): Promise<CategoryOption[]> {
    const { data } = await http.get<unknown>('/inventory/categories/options')
    return categoryOptionsEnvelope.parse(data).data
  },

  // --- categories (Inventory 06) ---------------------------------------------------------

  async listCategories(filters: CategoryFilters): Promise<Paginated<Category>> {
    const { data } = await http.get<unknown>('/inventory/categories', { params: toCategoryParams(filters) })
    const parsed = categoryListEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  async createCategory(name: string): Promise<Category> {
    const { data } = await http.post<unknown>('/inventory/categories', { name })
    return categoryEnvelope.parse(data).data
  },

  async createSuggestedCategories(): Promise<SuggestedCategories> {
    const { data } = await http.post<unknown>('/inventory/categories/suggested')
    return suggestedEnvelope.parse(data).data
  },

  async renameCategory(categoryId: string, name: string): Promise<Category> {
    const { data } = await http.patch<unknown>(categoryUrl(categoryId), { name })
    return categoryEnvelope.parse(data).data
  },

  async setCategoryStatus(categoryId: string, isActive: boolean): Promise<Category> {
    const { data } = await http.patch<unknown>(`${categoryUrl(categoryId)}/status`, { is_active: isActive })
    return categoryEnvelope.parse(data).data
  },

  async deleteCategory(categoryId: string): Promise<void> {
    // 204 without body: nothing to validate
    await http.delete(categoryUrl(categoryId))
  },

  async setItemStatus(itemId: string, isActive: boolean): Promise<void> {
    // The body (ItemOut) is not used here: the queries are invalidated (Inventory 05 §6)
    await http.patch(`${itemUrl(itemId)}/status`, { is_active: isActive })
  },
}
