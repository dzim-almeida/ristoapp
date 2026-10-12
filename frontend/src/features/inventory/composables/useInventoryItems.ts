import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { inventoryKeys } from '../constants'
import { inventoryService } from '../service'
import type { InventoryFilters } from '../types'

/**
 * Page of the item list. keepPreviousData: changing the page or a filter keeps the current
 * rows (busy) until the new ones arrive, instead of flashing the skeleton.
 */
export function useInventoryItems(filters: Ref<InventoryFilters>) {
  return useQuery({
    queryKey: computed(() => inventoryKeys.items(filters.value)),
    queryFn: () => inventoryService.listItems(filters.value),
    placeholderData: keepPreviousData,
  })
}
