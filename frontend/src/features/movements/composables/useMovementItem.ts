import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { movementsKeys } from '../constants'
import { movementsService } from '../service'

/**
 * Detail of the chosen item: balance, average cost, last purchase and units (D4: the list does
 * not carry them). gcTime 0: a balance from an earlier opening is never shown.
 */
export function useMovementItem(itemId: Ref<string | null>) {
  return useQuery({
    queryKey: computed(() => movementsKeys.item(itemId.value ?? '')),
    queryFn: () => movementsService.getItem(itemId.value as string),
    enabled: computed(() => itemId.value !== null),
    gcTime: 0,
  })
}
