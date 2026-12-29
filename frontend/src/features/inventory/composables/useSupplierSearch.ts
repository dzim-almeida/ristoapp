import { refDebounced } from '@vueuse/core'
import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { inventoryKeys, SUPPLIER_SEARCH_DEBOUNCE_MS, SUPPLIER_SEARCH_MIN_LENGTH } from '../constants'
import { inventoryService } from '../service'

/** Active suppliers to link to the item, from 2 letters on (Inventory 56 §8.4). */
export function useSupplierSearch(term: Ref<string>) {
  const debounced = refDebounced(term, SUPPLIER_SEARCH_DEBOUNCE_MS)
  const trimmed = computed(() => debounced.value.trim())
  return useQuery({
    queryKey: computed(() => inventoryKeys.supplierSearch(trimmed.value)),
    queryFn: () => inventoryService.searchSuppliers(trimmed.value),
    enabled: computed(() => trimmed.value.length >= SUPPLIER_SEARCH_MIN_LENGTH),
    retry: false,
  })
}
