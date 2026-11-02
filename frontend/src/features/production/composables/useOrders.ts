import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { productionKeys } from '../constants'
import { productionService } from '../service'
import type { OrdersQuery } from '../types'

/** Page of the order list; keeps the current rows (busy) until the next ones arrive. */
export function useOrders(query: Ref<OrdersQuery>) {
  return useQuery({
    queryKey: computed(() => productionKeys.list(query.value)),
    queryFn: () => productionService.listOrders(query.value),
    placeholderData: keepPreviousData,
  })
}
