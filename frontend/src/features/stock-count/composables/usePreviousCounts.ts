import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'
import type { Execution } from '../types'

/** The counts of the same kind before this one (Stock-Count 67 §6.5); waits for the detail of the count. */
export function usePreviousCounts(execution: Ref<Execution | null>) {
  return useQuery({
    queryKey: computed(() => stockCountKeys.previousCounts(execution.value?.id ?? '')),
    queryFn: () => stockCountService.listPreviousCounts(execution.value!),
    enabled: computed(() => execution.value !== null),
    retry: false,
  })
}
