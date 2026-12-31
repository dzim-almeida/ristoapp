// Item and item group options for the selection of a count (Stock-Count 08 and 55).
import { http } from '@/shared/api/client'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'
import { itemGroupOptionSchema, itemOptionSchema } from '@/features/stock-count/schemas/item-option.schema'
import type {
  ItemGroupOption,
  ItemOption,
  ItemSearch,
  Paginated,
} from '@/features/stock-count/types'
import { toItemSearchParams } from './requests'

const itemOptionsEnvelope = paginatedEnvelope(itemOptionSchema)
const itemGroupOptionsEnvelope = successEnvelope(itemGroupOptionSchema.array())

export const groupsService = {
  /** Active items for the add items dialog: one page of up to 100 (§9.4). */
  async searchItems(query: ItemSearch): Promise<Paginated<ItemOption>> {
    const { data } = await http.get<unknown>('/inventory/items', { params: toItemSearchParams(query) })
    const parsed = itemOptionsEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  /** The item groups of the company, by name (GET /inventory/groups/options; remodeling decision 186). */
  async listItemGroupOptions(): Promise<ItemGroupOption[]> {
    const { data } = await http.get<unknown>('/inventory/groups/options')
    return itemGroupOptionsEnvelope.parse(data).data
  },
}
