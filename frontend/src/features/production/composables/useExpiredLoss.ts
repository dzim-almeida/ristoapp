// "Registrar perda" of an expired separated (Production 09 §9.4, decision 64): every role.
import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed, ref } from 'vue'

import { toApiError, type ApiError } from '@/shared/api/errors'

import { productionKeys } from '../constants'
import type { OperatorIdentity } from '../types'
import { isPinError } from './usePinErrors'
import { useProductionApi } from './useProductionApi'

export function useExpiredLoss() {
  const { api, key } = useProductionApi()
  const queryClient = useQueryClient()
  const mutation = useMutation({
    mutationFn: ({ lotId, operator }: { lotId: string; operator?: OperatorIdentity }) =>
      operator ? api.registerExpiredLoss(lotId, operator) : api.registerExpiredLoss(lotId),
    gcTime: 0,
  })
  /** The refusal of the PIN of the last attempt, on the device (Production 19). */
  const pinError = ref<ApiError | null>(null)

  /** null when done; the message of the refusal (SEPARATED_NOT_EXPIRED) otherwise. */
  async function register(lotId: string, operator?: OperatorIdentity): Promise<string | null> {
    pinError.value = null
    try {
      await mutation.mutateAsync({ lotId, operator })
      void queryClient.invalidateQueries({ queryKey: key(['inventory']) })
      void queryClient.invalidateQueries({ queryKey: key(productionKeys.all) })
      return null
    } catch (error) {
      const refused = toApiError(error)
      if (isPinError(refused)) pinError.value = refused
      return refused.message
    } finally {
      mutation.reset()
    }
  }

  return { register, pinError, pending: computed(() => mutation.isPending.value) }
}
