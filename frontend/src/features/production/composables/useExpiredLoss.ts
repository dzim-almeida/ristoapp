// "Registrar perda" of an expired separated (Production 09 §9.4, decision 64): every role.
import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { productionKeys } from '../constants'
import { productionService } from '../service'

export function useExpiredLoss() {
  const queryClient = useQueryClient()
  const mutation = useMutation({ mutationFn: (lotId: string) => productionService.registerExpiredLoss(lotId), gcTime: 0 })

  /** null when done; the message of the refusal (SEPARATED_NOT_EXPIRED) otherwise. */
  async function register(lotId: string): Promise<string | null> {
    try {
      await mutation.mutateAsync(lotId)
      void queryClient.invalidateQueries({ queryKey: ['inventory'] })
      void queryClient.invalidateQueries({ queryKey: productionKeys.all })
      return null
    } catch (error) {
      return toApiError(error).message
    } finally {
      mutation.reset()
    }
  }

  return { register, pending: computed(() => mutation.isPending.value) }
}
