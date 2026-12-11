import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'

/** The lots of a semi-prepared item, read on demand when its row opens (read only). */
export function useItemLots(executionId: Ref<string>, itemId: Ref<string>, enabled: Ref<boolean>) {
  return useQuery({
    queryKey: computed(() => stockCountKeys.lots(executionId.value, itemId.value)),
    queryFn: () => stockCountService.getItemLots(executionId.value, itemId.value),
    enabled,
  })
}
