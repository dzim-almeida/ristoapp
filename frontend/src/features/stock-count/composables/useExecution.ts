import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'

/** One execution (ExecutionOut); off without an id. */
export function useExecution(id: Ref<string | null>) {
  return useQuery({
    queryKey: computed(() => stockCountKeys.execution(id.value ?? '')),
    queryFn: () => stockCountService.getExecution(id.value!),
    enabled: computed(() => id.value !== null),
    retry: false,
  })
}
