import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { purchasingKeys } from '../constants'
import { purchaseService } from '../service'

// An id that is not a UUID answers 422 or 404: both are "not found" (as usePurchase)
const NOT_FOUND_CODES = new Set(['PURCHASE_LIST_NOT_FOUND', 'VALIDATION_ERROR'])

/** The purchase list of the route (Purchasing 15 §8.2). No retry on a miss; the edit form (Purchasing 16) reads it too. */
export function usePurchaseList(listId: Ref<string | undefined>) {
  const query = useQuery({
    queryKey: computed(() => purchasingKeys.purchaseList(listId.value ?? '')),
    queryFn: () => purchaseService.getPurchaseList(listId.value as string),
    enabled: computed(() => Boolean(listId.value)),
    refetchOnWindowFocus: false,
    retry: false,
  })
  const notFound = computed(() => query.isError.value && NOT_FOUND_CODES.has(toApiError(query.error.value).code))
  return { query, notFound }
}
