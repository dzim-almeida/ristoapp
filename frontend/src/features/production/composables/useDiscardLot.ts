// "Descartar vencido" (Production 23 §10.4, decision 163): the whole balance of an expired lot, as a
// loss "Validade vencida", with the justification of who discards. Every role; never automatic.
import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed } from 'vue'

import { toApiError, type ApiError } from '@/shared/api/errors'

import { lotKeys, productionKeys } from '../constants'
import type { AnyLot, OperatorIdentity } from '../types'
import { isPinError } from '@/shared/composables/usePinErrors'
import { useProductionApi } from './useProductionApi'

export function useDiscardLot() {
  const { api, key } = useProductionApi()
  const queryClient = useQueryClient()
  // The operator only on the device: who confirms with the PIN (Production 19)
  const mutation = useMutation({
    mutationFn: ({ lotId, justification, operator }: { lotId: string; justification: string; operator?: OperatorIdentity }) =>
      operator ? api.discardLot(lotId, { justification }, operator) : api.discardLot(lotId, { justification }),
    gcTime: 0,
  })

  /** The lot after the discard, or the refusal (LOT_NOT_EXPIRED, LOT_DEPLETED; `pin` on the device). */
  async function discard(
    lotId: string,
    justification: string,
    operator?: OperatorIdentity,
  ): Promise<{ lot: AnyLot } | { error: string; pin?: ApiError }> {
    try {
      const lot = await mutation.mutateAsync({ lotId, justification, operator })
      queryClient.setQueryData(key(lotKeys.lot(lotId)), lot)
      void queryClient.invalidateQueries({ queryKey: key(['inventory']) })
      void queryClient.invalidateQueries({ queryKey: key(productionKeys.all) })
      return { lot }
    } catch (error) {
      const refused = toApiError(error)
      return isPinError(refused) ? { error: refused.message, pin: refused } : { error: refused.message }
    } finally {
      mutation.reset()
    }
  }

  return { discard, pending: computed(() => mutation.isPending.value) }
}
