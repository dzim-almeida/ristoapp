import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { productionKeys } from '../constants'
import type { OrdersQuery } from '../types'
import { useProductionApi } from './useProductionApi'

/** Page of the order list; keeps the current rows (busy) until the next ones arrive. */
export function useOrders(query: Ref<OrdersQuery>) {
  const { api, key } = useProductionApi()
  return useQuery({
    queryKey: computed(() => key(productionKeys.list(query.value))),
    queryFn: () => api.listOrders(query.value),
    placeholderData: keepPreviousData,
  })
}
