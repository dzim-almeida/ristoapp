import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { CATEGORY_OPTIONS_STALE_MS, inventoryKeys } from '../constants'
import { inventoryService } from '../service'

/**
 * The group chosen in the item form, with the categories linked to it (Inventory 49 §8.1):
 * the same query as the group screen. Only runs with a group chosen.
 */
export function useGroupCategoryChoices(groupId: Ref<string | null>) {
  return useQuery({
    queryKey: computed(() => inventoryKeys.group(groupId.value ?? '')),
    queryFn: () => inventoryService.getGroup(groupId.value as string),
    enabled: computed(() => groupId.value !== null),
    staleTime: CATEGORY_OPTIONS_STALE_MS,
  })
}
