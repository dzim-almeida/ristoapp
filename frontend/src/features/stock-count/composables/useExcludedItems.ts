import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'

/** The excluded items, out of the totals: their own block (Stock-Count 06 D11). */
export function useExcludedItems(executionId: Ref<string>, enabled: Ref<boolean>) {
  return useQuery({
    queryKey: computed(() => stockCountKeys.excluded(executionId.value)),
    queryFn: () => stockCountService.listExcludedItems(executionId.value),
    enabled,
  })
}
