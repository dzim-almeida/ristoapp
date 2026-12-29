import { useQuery } from '@tanstack/vue-query'

import { purchasingKeys, SUMMARY_STALE_MS } from '../constants'
import { purchaseService } from '../service'

/** The four numbers of the month on top of the list of purchases (Purchasing 18 §8.4). Every write invalidates `purchasingKeys.all`. */
export function usePurchasesSummary() {
  return useQuery({
    queryKey: purchasingKeys.purchasesSummary(),
    queryFn: () => purchaseService.getPurchasesSummary(),
    staleTime: SUMMARY_STALE_MS,
    refetchOnWindowFocus: false,
    retry: false,
  })
}
