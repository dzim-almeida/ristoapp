// The "Lotes" block of a semi-prepared item (Inventory 20 §8.1): its lots and the discard of an
// expired one. The discard reloads the whole inventory (§7).
import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, ref, type Ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { inventoryKeys } from '../constants'
import { LOT_DISCARD_JUSTIFICATION_MESSAGE } from '../schemas/lot-discard-form.schema'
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
  const mutation = useMutation({
    // Without a justification (the label reading, A14, has no field for it yet) the call stays as it was
    mutationFn: ({ lotId, justification }: { lotId: string; justification?: string }) =>
      justification === undefined ? inventoryService.discardLot(lotId) : inventoryService.discardLot(lotId, justification),
    gcTime: 0,
  })
  /** The API's 422 on the justification, shown under its field instead of in the alert. */
  const justificationError = ref<string | null>(null)

  /** null when done; the message of the refusal (LOT_NOT_EXPIRED, LOT_DEPLETED) otherwise. */
  async function discard(lotId: string, justification?: string): Promise<string | null> {
    justificationError.value = null
    try {
      await mutation.mutateAsync({ lotId, justification })
      return null
    } catch (error) {
      const apiError = toApiError(error)
      if (apiError.fields.justification) {
        justificationError.value = LOT_DISCARD_JUSTIFICATION_MESSAGE
        return LOT_DISCARD_JUSTIFICATION_MESSAGE
      }
      return apiError.message
    } finally {
      mutation.reset()
      // Done or refused in a race, the block shows the lot as it is now
      void queryClient.invalidateQueries({ queryKey: inventoryKeys.all })
    }
  }

  return { discard, justificationError, pending: computed(() => mutation.isPending.value) }
}
