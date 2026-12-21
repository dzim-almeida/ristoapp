// Item and category options for the selection of a count (Stock-Count 08).
import { http } from '@/shared/api/client'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'
import { categoryOptionSchema, itemOptionSchema } from '@/features/stock-count/schemas/item-option.schema'
import type {
  CategoryOption,
  ItemOption,
  ItemSearch,
  Paginated,
} from '@/features/stock-count/types'
import { toItemSearchParams } from './requests'

const itemOptionsEnvelope = paginatedEnvelope(itemOptionSchema)
const categoryOptionsEnvelope = successEnvelope(categoryOptionSchema.array())

export const groupsService = {
  /** Active items for the add items dialog: one page of up to 100 (§9.4). */
  async searchItems(query: ItemSearch): Promise<Paginated<ItemOption>> {
    const { data } = await http.get<unknown>('/inventory/items', { params: toItemSearchParams(query) })
    const parsed = itemOptionsEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  async listCategoryOptions(): Promise<CategoryOption[]> {
    const { data } = await http.get<unknown>('/inventory/categories/options')
    return categoryOptionsEnvelope.parse(data).data
  },
}
