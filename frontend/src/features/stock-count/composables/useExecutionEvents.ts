import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'

/** The trail of an execution, newest first; its failure stays in its own block (case 35). */
export function useExecutionEvents(executionId: Ref<string>, enabled: Ref<boolean>) {
  return useQuery({
    queryKey: computed(() => stockCountKeys.events(executionId.value)),
    queryFn: () => stockCountService.listExecutionEvents(executionId.value),
    enabled,
    retry: false,
  })
}
