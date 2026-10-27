import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { inventoryKeys } from '../constants'
import { inventoryService } from '../service'
import type { ItemKind } from '../types'

/** Numbers of the chosen kind: they do not change with the list filters (Inventory 03 §4.2, 13 §6.1). */
export function useInventorySummary(kind: Ref<ItemKind | null>) {
  return useQuery({
    queryKey: computed(() => inventoryKeys.summary(kind.value)),
    queryFn: () => inventoryService.getSummary(kind.value),
  })
}
