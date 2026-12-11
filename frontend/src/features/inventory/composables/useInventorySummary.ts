import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { inventoryKeys } from '../constants'
import { inventoryService } from '../service'
import type { ItemKind } from '../types'

/** Numbers of the chosen kind: they do not change with the list filters (Inventory 03 §4.2, 13 §6.1). */
export function useInventorySummary(kind: Ref<ItemKind | null>, enabled: Ref<boolean> = computed(() => true)) {
  return useQuery({
    queryKey: computed(() => inventoryKeys.summary(kind.value)),
    queryFn: () => inventoryService.getSummary(kind.value),
    // The cook has no cards: the summary is the admin's and the stockist's (Inventory 41 §9)
    enabled,
  })
}
