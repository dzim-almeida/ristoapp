import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { productionKeys } from '../constants'
import { useProductionApi } from './useProductionApi'

/**
 * The order of the detail page (Production 06 §8). A 404 (gone or of another company) is "not
 * found", not an error to retry. The balances refresh when the window gets the focus back.
 */
export function useOrder(orderId: Ref<string>) {
  const { api, key } = useProductionApi()
  const query = useQuery({
    queryKey: computed(() => key(productionKeys.order(orderId.value))),
    queryFn: () => api.getOrder(orderId.value),
    retry: (count, error) => toApiError(error).status !== 404 && count < 1,
  })
  const notFound = computed(() => query.isError.value && toApiError(query.error.value).status === 404)
  return {
    order: computed(() => query.data.value ?? null),
    loading: computed(() => query.isPending.value && !query.isError.value),
    notFound,
    error: computed(() => query.isError.value && !notFound.value),
    refetch: () => query.refetch(),
  }
}
