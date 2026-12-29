import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'

/** The summary of the result: accuracy, shortages, surpluses (the values only for the admin). */
export function useResultSummary(executionId: Ref<string>, enabled: Ref<boolean>) {
  return useQuery({
    queryKey: computed(() => stockCountKeys.resultSummary(executionId.value)),
    queryFn: () => stockCountService.getResultSummary(executionId.value),
    enabled,
    retry: false,
  })
}
