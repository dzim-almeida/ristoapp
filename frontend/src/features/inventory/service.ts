import { http } from '@/shared/api/client'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'

import { INVENTORY_PAGE_SIZE } from './constants'
import { categoryOptionSchema } from './schemas/category.schema'
import { itemListSchema, itemsSummarySchema } from './schemas/item.schema'
import type { CategoryOption, InventoryFilters, ItemListEntry, ItemsSummary, Paginated } from './types'

const listEnvelope = paginatedEnvelope(itemListSchema)
const summaryEnvelope = successEnvelope(itemsSummarySchema)
const categoryOptionsEnvelope = successEnvelope(categoryOptionSchema.array())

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

  async setItemStatus(itemId: string, isActive: boolean): Promise<void> {
    // The body (ItemOut) is not used here: the queries are invalidated (Inventory 05 §6)
    await http.patch(`${itemUrl(itemId)}/status`, { is_active: isActive })
  },
}
