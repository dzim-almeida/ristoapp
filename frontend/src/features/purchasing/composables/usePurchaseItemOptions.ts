import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { refDebounced } from '@vueuse/core'
import { computed, type Ref } from 'vue'

import { PURCHASE_ITEM_SEARCH_MIN_LENGTH, purchasingKeys, SEARCH_DEBOUNCE_MS } from '../constants'
import { purchaseService } from '../service'

/** Search of items for the purchase: debounced, and only with at least two characters (Purchasing 06 §9.5). */
export function usePurchaseItemOptions(searchText: Ref<string>) {
  const debounced = refDebounced(searchText, SEARCH_DEBOUNCE_MS)
  const term = computed(() => debounced.value.trim())
  return useQuery({
    queryKey: computed(() => purchasingKeys.purchaseItemOptions(term.value)),
    queryFn: () => purchaseService.listPurchaseItemOptions(term.value),
    enabled: computed(() => term.value.length >= PURCHASE_ITEM_SEARCH_MIN_LENGTH),
    staleTime: 0,
    placeholderData: keepPreviousData,
    retry: false,
  })
}
