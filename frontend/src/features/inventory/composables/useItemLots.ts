// The "Lotes" block of a semi-prepared item (Inventory 20 §8.1): its lots and the discard of an
// expired one. The discard reloads the whole inventory (§7).
import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { inventoryKeys } from '../constants'
import { inventoryService } from '../service'

export function useItemLots(itemId: Ref<string>, enabled: Ref<boolean>) {
  return useQuery({
    queryKey: computed(() => inventoryKeys.itemLots(itemId.value)),
    queryFn: () => inventoryService.listItemLots(itemId.value),
    enabled,
  })
}

export function useDiscardItemLot() {
  const queryClient = useQueryClient()
  const mutation = useMutation({ mutationFn: (lotId: string) => inventoryService.discardLot(lotId), gcTime: 0 })

  /** null when done; the message of the refusal (LOT_NOT_EXPIRED, LOT_DEPLETED) otherwise. */
  async function discard(lotId: string): Promise<string | null> {
    try {
      await mutation.mutateAsync(lotId)
      return null
    } catch (error) {
      return toApiError(error).message
    } finally {
      mutation.reset()
      // Done or refused in a race, the block shows the lot as it is now
      void queryClient.invalidateQueries({ queryKey: inventoryKeys.all })
    }
  }

  return { discard, pending: computed(() => mutation.isPending.value) }
}
