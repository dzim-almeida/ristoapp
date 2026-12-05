import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'

/** Pause and resume a routine (PATCH /routines/{id}/status), for the detail and the overview menu. */
export function useSetRoutineStatus() {
  const client = useQueryClient()
  const error = ref<string | null>(null)

  const mutation = useMutation({
    mutationFn: ({ id, status }: { id: string; status: 'active' | 'paused' }) => stockCountService.setRoutineStatus(id, status),
    onSuccess: () => client.invalidateQueries({ queryKey: stockCountKeys.all }),
  })

  /** The notice of the change, or null with the error set. */
  async function setStatus(routine: { id: string }, status: 'active' | 'paused'): Promise<string | null> {
    error.value = null
    try {
      await mutation.mutateAsync({ id: routine.id, status })
      return status === 'paused' ? 'Rotina pausada.' : 'Rotina retomada.'
    } catch (failure) {
      const apiError = toApiError(failure)
      error.value =
        apiError.code === 'ROUTINE_NOT_FOUND' ? 'Rotina não encontrada.' : 'Não foi possível mudar a situação da rotina. Tente novamente.'
      return null
    }
  }

  return { setStatus, pending: mutation.isPending, error }
}
