import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { purchasingKeys } from '../constants'
import { purchaseService } from '../service'
import type { PurchaseListFilters } from '../types'

/** Page of the purchase lists; keeps the current rows while the next ones load. */
export function usePurchaseLists(filters: Ref<PurchaseListFilters>) {
  return useQuery({
    queryKey: computed(() => purchasingKeys.purchaseLists(filters.value)),
    queryFn: () => purchaseService.listPurchaseLists(filters.value),
    placeholderData: keepPreviousData,
  })
}
