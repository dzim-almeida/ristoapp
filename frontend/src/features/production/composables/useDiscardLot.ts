// "Descartar lote" (Production 08 §9.3, decision 69): the Perda "Validade vencida" of the whole
// balance of an expired lot. Every role; never automatic.
import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { lotKeys, productionKeys } from '../constants'
import { productionService } from '../service'
import type { Lot } from '../types'

export function useDiscardLot() {
  const queryClient = useQueryClient()
  const mutation = useMutation({ mutationFn: (lotId: string) => productionService.discardLot(lotId), gcTime: 0 })

  /** The lot after the discard, or the message of the refusal (LOT_NOT_EXPIRED, LOT_DEPLETED). */
  async function discard(lotId: string): Promise<{ lot: Lot } | { error: string }> {
    try {
      const lot = await mutation.mutateAsync(lotId)
      queryClient.setQueryData(lotKeys.lot(lotId), lot)
      void queryClient.invalidateQueries({ queryKey: ['inventory'] })
      void queryClient.invalidateQueries({ queryKey: productionKeys.all })
      return { lot }
    } catch (error) {
      return { error: toApiError(error).message }
    } finally {
      mutation.reset()
    }
  }

  return { discard, pending: computed(() => mutation.isPending.value) }
}
