import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'

/** One count of the cook with only his cards (CookExecutionOut); off without an id; no retry, for the 404. */
export function useCookExecution(id: Ref<string | null>) {
  return useQuery({
    queryKey: computed(() => stockCountKeys.cookExecution(id.value ?? '')),
    queryFn: () => stockCountService.getCookExecution(id.value!),
    enabled: computed(() => id.value !== null),
    retry: false,
  })
}
