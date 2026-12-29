import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { inventoryKeys } from '../constants'
import { inventoryService } from '../service'

/**
 * Numbers of the groups of the filter: the other list filters do not change them (Inventory 03 §4.2, 49 D2).
 */
export function useInventorySummary(groupIds: Ref<string[]>, enabled: Ref<boolean> = computed(() => true)) {
  return useQuery({
    queryKey: computed(() => inventoryKeys.summary(groupIds.value)),
    queryFn: () => inventoryService.getSummary(groupIds.value),
    // The cook has no cards: the summary is the admin's and the stockist's (Inventory 41 §9)
    enabled,
  })
}
