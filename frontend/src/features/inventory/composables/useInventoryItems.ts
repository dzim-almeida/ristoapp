import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, ref, type Ref } from 'vue'

import { inventoryKeys } from '../constants'
import { inventoryService } from '../service'
import type { InventoryFilters } from '../types'

/**
 * Page of the item list. keepPreviousData: changing the page or a filter keeps the current
 * rows (busy) until the new ones arrive, instead of flashing the skeleton.
 * `cook`: the cook's list, with only name, unit, category and kind (Inventory 41 §9).
 */
export function useInventoryItems(filters: Ref<InventoryFilters>, cook: Ref<boolean> = ref(false)) {
  return useQuery({
    queryKey: computed(() => [...inventoryKeys.items(filters.value), cook.value ? 'cook' : 'full'] as const),
    queryFn: () => (cook.value ? inventoryService.listCookItems(filters.value) : inventoryService.listItems(filters.value)),
    placeholderData: keepPreviousData,
  })
}
