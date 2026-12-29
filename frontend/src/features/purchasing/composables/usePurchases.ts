import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { purchasingKeys } from '../constants'
import { purchaseService } from '../service'
import type { PurchaseFilters } from '../types'

/** Page of the purchase list; keeps the current rows while the next ones load. */
export function usePurchases(filters: Ref<PurchaseFilters>) {
  return useQuery({
    queryKey: computed(() => purchasingKeys.purchases(filters.value)),
    queryFn: () => purchaseService.listPurchases(filters.value),
    placeholderData: keepPreviousData,
  })
}
