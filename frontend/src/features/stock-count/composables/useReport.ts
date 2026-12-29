import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'

/** The report of a validated count (Stock-Count 21); a reversed one answers COUNT_REVERSED. */
export function useReport(executionId: Ref<string>) {
  return useQuery({
    queryKey: computed(() => stockCountKeys.report(executionId.value)),
    queryFn: () => stockCountService.getReport(executionId.value),
    enabled: computed(() => executionId.value !== ''),
    retry: false,
  })
}
