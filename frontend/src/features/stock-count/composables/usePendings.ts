import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'

/**
 * GET /pendings of the review (admin, awaiting validation; Stock-Count 19 §10.2). Read again on the
 * focus of the window: an Entry launched in the other tab (D2) changes them.
 */
export function usePendings(executionId: Ref<string>, enabled: Ref<boolean>) {
  return useQuery({
    queryKey: computed(() => stockCountKeys.pendings(executionId.value)),
    queryFn: () => stockCountService.getPendings(executionId.value),
    enabled,
    refetchOnWindowFocus: true,
  })
}
