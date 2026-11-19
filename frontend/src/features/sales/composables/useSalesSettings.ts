import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { salesKeys } from '../constants'
import { salesService } from '../service'
import type { Rhythm } from '../types'

const SAVE_FAILED = 'Não foi possível salvar o ritmo.'
const CHOOSE_RHYTHM = 'Escolha um ritmo.'

/**
 * Saves the rhythm (PATCH /sales/settings). The status reads the rhythm too, so both reload
 * (Sales 10 §8). The error stays here for the dialog, which stays open (§10).
 */
export function useSalesSettings() {
  const queryClient = useQueryClient()
  const error = ref<string | null>(null)

  const mutation = useMutation({
    mutationFn: (rhythm: Rhythm) => salesService.updateSettings(rhythm),
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: salesKeys.status }),
        queryClient.invalidateQueries({ queryKey: salesKeys.settings }),
      ])
    },
  })

  /** true when saved; false keeps the dialog open with the message. */
  async function save(rhythm: Rhythm): Promise<boolean> {
    error.value = null
    try {
      await mutation.mutateAsync(rhythm)
      return true
    } catch (failure) {
      error.value = toApiError(failure).code === 'VALIDATION_ERROR' ? CHOOSE_RHYTHM : SAVE_FAILED
      return false
    }
  }

  return { save, saving: mutation.isPending, error, resetError: () => (error.value = null) }
}
