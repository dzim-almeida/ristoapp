import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { inventoryKeys } from '../constants'
import { inventoryService } from '../service'
import type { ItemKind } from '../types'

/**
 * Numbers of the chosen kind and groups: the other list filters do not change them (Inventory 03 §4.2,
 * 13 §6.1, 49 D2).
 */
export function useInventorySummary(
  kind: Ref<ItemKind | null>,
  groupIds: Ref<string[]>,
  enabled: Ref<boolean> = computed(() => true),
) {
  return useQuery({
    queryKey: computed(() => inventoryKeys.summary(kind.value, groupIds.value)),
    queryFn: () => inventoryService.getSummary(kind.value, groupIds.value),
    // The cook has no cards: the summary is the admin's and the stockist's (Inventory 41 §9)
    enabled,
  })
}
