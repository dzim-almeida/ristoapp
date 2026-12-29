import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { refDebounced } from '@vueuse/core'
import { computed, type Ref } from 'vue'

import { ITEM_SEARCH_MIN_LENGTH, purchasingKeys, SEARCH_DEBOUNCE_MS } from '../constants'
import { supplierService } from '../service'

/** Search of items to link: debounced, and only with at least two characters (Purchasing 04 §8.4). */
export function useItemOptions(supplierId: Ref<string>, searchText: Ref<string>) {
  const debounced = refDebounced(searchText, SEARCH_DEBOUNCE_MS)
  const term = computed(() => debounced.value.trim())
  return useQuery({
    queryKey: computed(() => purchasingKeys.itemOptions(supplierId.value, term.value)),
    queryFn: () => supplierService.listItemOptions(supplierId.value, term.value),
    enabled: computed(() => term.value.length >= ITEM_SEARCH_MIN_LENGTH),
    staleTime: 0,
    placeholderData: keepPreviousData,
    retry: false,
  })
}
