// Groups of items, item and category options (Stock-Count 08).
import { http } from '@/shared/api/client'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'
import { groupListSchema, groupSchema } from '@/features/stock-count/schemas/group.schema'
import { categoryOptionSchema, itemOptionSchema } from '@/features/stock-count/schemas/item-option.schema'
import type { GroupBody } from '@/features/stock-count/schemas/group-form.schema'
import type {
  CategoryOption,
  Group,
  GroupListEntry,
  GroupsFilters,
  ItemOption,
  ItemSearch,
  Paginated,
} from '@/features/stock-count/types'
import { toGroupParams, toItemSearchParams } from './requests'

const groupsEnvelope = paginatedEnvelope(groupListSchema)
const groupEnvelope = successEnvelope(groupSchema)
const itemOptionsEnvelope = paginatedEnvelope(itemOptionSchema)
const categoryOptionsEnvelope = successEnvelope(categoryOptionSchema.array())

export const groupsService = {
  async listGroups(filters: GroupsFilters): Promise<Paginated<GroupListEntry>> {
    const { data } = await http.get<unknown>('/stock-count/groups', { params: toGroupParams(filters) })
    const parsed = groupsEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  async getGroup(id: string): Promise<Group> {
    const { data } = await http.get<unknown>(`/stock-count/groups/${id}`)
    return groupEnvelope.parse(data).data
  },

  async createGroup(body: GroupBody): Promise<Group> {
    const { data } = await http.post<unknown>('/stock-count/groups', body)
    return groupEnvelope.parse(data).data
  },

  /** PATCH: only the fields that changed. */
  async updateGroup(id: string, body: Partial<GroupBody>): Promise<Group> {
    const { data } = await http.patch<unknown>(`/stock-count/groups/${id}`, body)
    return groupEnvelope.parse(data).data
  },

  async setGroupStatus(id: string, isActive: boolean): Promise<Group> {
    const { data } = await http.patch<unknown>(`/stock-count/groups/${id}/status`, { is_active: isActive })
    return groupEnvelope.parse(data).data
  },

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
