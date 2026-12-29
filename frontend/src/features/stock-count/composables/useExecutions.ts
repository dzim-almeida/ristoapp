import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'
import type { ExecutionsQuery } from '../types'

/** Page of the executions. keepPreviousData: paging keeps the current rows until the new ones arrive. */
export function useExecutions(query: Ref<ExecutionsQuery>) {
  return useQuery({
    queryKey: computed(() => stockCountKeys.executions(query.value)),
    queryFn: () => stockCountService.listExecutions(query.value),
    placeholderData: keepPreviousData,
  })
}
