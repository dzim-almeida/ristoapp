import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { purchasingKeys } from '../constants'
import { purchaseService } from '../service'

const NOT_FOUND_CODES = new Set(['PURCHASE_NOT_FOUND', 'VALIDATION_ERROR'])

/** The purchase of the route. It never refetches by itself while the form is open: a refresh would reseed the typed data. */
export function usePurchase(purchaseId: Ref<string | undefined>) {
  const query = useQuery({
    queryKey: computed(() => purchasingKeys.purchase(purchaseId.value ?? '')),
    queryFn: () => purchaseService.getPurchase(purchaseId.value as string),
    enabled: computed(() => Boolean(purchaseId.value)),
    refetchOnWindowFocus: false,
    retry: false,
  })
  // An id that is not a UUID answers 422 or 404: both are "not found"
  const notFound = computed(() => query.isError.value && NOT_FOUND_CODES.has(toApiError(query.error.value).code))
  return { query, notFound }
}
