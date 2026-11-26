import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'

/** The rounds of an item, the newest first (admin only). */
export function useRounds(executionId: Ref<string>, itemId: Ref<string | null>) {
  return useQuery({
    queryKey: computed(() => stockCountKeys.rounds(executionId.value, itemId.value ?? '')),
    queryFn: () => stockCountService.getItemRounds(executionId.value, itemId.value!),
    enabled: computed(() => itemId.value !== null),
  })
}
