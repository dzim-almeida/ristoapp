import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'

/**
 * The pendings with the labels the admin discards (Stock-Count 16, Revisão 12). Read only while there is a discard:
 * without one, GET /pendings is the answer. The previous answer stays on screen while the next one is read.
 */
export function usePendingsPreview(executionId: Ref<string>, discards: Ref<string[]>, enabled: Ref<boolean>) {
  const ids = computed(() => [...new Set(discards.value)].sort())
  return useQuery({
    queryKey: computed(() => stockCountKeys.pendingsPreview(executionId.value, ids.value)),
    queryFn: () => stockCountService.previewPendings(executionId.value, ids.value),
    enabled: computed(() => enabled.value && ids.value.length > 0),
    placeholderData: keepPreviousData,
    retry: false,
  })
}
