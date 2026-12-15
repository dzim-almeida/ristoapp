import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { inventoryKeys } from '../constants'
import { inventoryService } from '../service'

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i

/** An id that is not a UUID is "not found" without asking the API (as Inventory 08 §5). */
export const isGroupId = (value: string): boolean => UUID.test(value)

/** A group with its categories (Inventory 48 §9). The global retry policy already skips a 404. */
export function useGroup(groupId: Ref<string>) {
  return useQuery({
    queryKey: computed(() => inventoryKeys.group(groupId.value)),
    queryFn: () => inventoryService.getGroup(groupId.value),
    enabled: computed(() => isGroupId(groupId.value)),
  })
}
