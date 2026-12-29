import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { movementsKeys } from '../constants'
import { movementsService } from '../service'

/**
 * What reversing the line would leave: read on every opening of the dialog (id null while it is
 * closed). It only informs: a failure neither warns nor blocks the reversal (Transactions 26 §6.1).
 */
export function useReversalPreview(movementId: Ref<string | null>) {
  return useQuery({
    queryKey: computed(() => movementsKeys.reversalPreview(movementId.value ?? '')),
    queryFn: () => movementsService.getReversalPreview(movementId.value as string),
    enabled: computed(() => movementId.value !== null),
    staleTime: 0,
    gcTime: 0,
    retry: false,
  })
}
