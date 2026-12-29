import { useQuery } from '@tanstack/vue-query'

import { purchasingKeys, RECOMMENDATIONS_STALE_MS } from '../constants'
import { purchaseService } from '../service'

/** The items to buy (Purchasing 07 §8.5). Only mounted on the draft; an error stays inside the card. */
export function useRecommendations() {
  return useQuery({
    queryKey: purchasingKeys.recommendations(),
    queryFn: () => purchaseService.getRecommendations(),
    staleTime: RECOMMENDATIONS_STALE_MS,
    retry: false,
  })
}
