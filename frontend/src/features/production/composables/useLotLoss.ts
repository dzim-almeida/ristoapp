// "Registrar perda" of a lot (Production 23 §10.3, decision 162): the labels lost of a portioned lot,
// or the whole pot, with the cause and the justification. The device confirms with the PIN.
import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed } from 'vue'

import { toApiError, type ApiError } from '@/shared/api/errors'
import { isPinError } from '@/shared/composables/usePinErrors'

import { lotKeys, productionKeys } from '../constants'
import type { AnyLot, LotLossPayload, OperatorIdentity } from '../types'
import { useProductionApi } from './useProductionApi'

export function useLotLoss() {
  const { api, key } = useProductionApi()
  const queryClient = useQueryClient()
  const mutation = useMutation({
    mutationFn: ({ lotId, payload, operator }: { lotId: string; payload: LotLossPayload; operator?: OperatorIdentity }) =>
      operator ? api.registerLotLoss(lotId, payload, operator) : api.registerLotLoss(lotId, payload),
    gcTime: 0,
  })

  /** The lot after the loss, or the refusal (LOT_LOSS_PORTIONS_INVALID, ...; `pin` on the device). */
  async function register(
    lotId: string,
    payload: LotLossPayload,
    operator?: OperatorIdentity,
  ): Promise<{ lot: AnyLot } | { error: string; pin?: ApiError }> {
    try {
      const lot = await mutation.mutateAsync({ lotId, payload, operator })
      queryClient.setQueryData(key(lotKeys.lot(lotId)), lot)
      void queryClient.invalidateQueries({ queryKey: key(['inventory']) })
      void queryClient.invalidateQueries({ queryKey: key(productionKeys.all) })
      void queryClient.invalidateQueries({ queryKey: key(lotKeys.labels(lotId)) })
      return { lot }
    } catch (error) {
      const refused = toApiError(error)
      return isPinError(refused) ? { error: refused.message, pin: refused } : { error: refused.message }
    } finally {
      mutation.reset()
    }
  }

  return { register, pending: computed(() => mutation.isPending.value) }
}
