import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { purchasingKeys } from '../constants'
import { purchaseService } from '../service'

/** The price analysis of a completed purchase (Purchasing 19 §8.2); read only while the view is open. No retry: the codes below are final. */
export function usePriceAnalysis(purchaseId: Ref<string>, enabled: Ref<boolean>) {
  const query = useQuery({
    queryKey: computed(() => purchasingKeys.priceAnalysis(purchaseId.value)),
    queryFn: () => purchaseService.getPriceAnalysis(purchaseId.value),
    enabled,
    refetchOnWindowFocus: false,
    retry: false,
  })
  const errorCode = computed(() => (query.isError.value ? toApiError(query.error.value).code : null))
  const notCompleted = computed(() => errorCode.value === 'PURCHASE_NOT_COMPLETED')
  return { query, errorCode, notCompleted }
}
