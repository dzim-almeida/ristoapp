import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { ref } from 'vue'
import { useRouter } from 'vue-router'

import { toApiError } from '@/shared/api/errors'

import { EXECUTION_ROUTE_NAME, stockCountKeys } from '../constants'
import { stockCountService } from '../service'
import { occurrenceError } from '../utils'

/**
 * "Iniciar" (D3): starts the startable date of the routine and opens the progress of the new
 * execution. A disabled default responsible asks "Quem conta?" and the start goes again with one.
 */
export function useStartOccurrence() {
  const router = useRouter()
  const client = useQueryClient()
  const error = ref<string | null>(null)
  /** RESPONSIBLE_INVALID: the screen asks who counts (§9.6). */
  const needsResponsible = ref(false)

  const mutation = useMutation({
    mutationFn: ({ routineId, date, responsibleId }: { routineId: string; date: string; responsibleId?: string }) =>
      stockCountService.startOccurrence(routineId, date, responsibleId),
    onSettled: () => client.invalidateQueries({ queryKey: stockCountKeys.all }),
  })

  async function start(routine: { id: string; startable_date: string | null }, responsibleId?: string): Promise<boolean> {
    error.value = null
    if (!routine.startable_date) return false
    try {
      const execution = await mutation.mutateAsync({ routineId: routine.id, date: routine.startable_date, responsibleId })
      needsResponsible.value = false
      if (router.hasRoute(EXECUTION_ROUTE_NAME)) await router.push({ name: EXECUTION_ROUTE_NAME, params: { executionId: execution.id } })
      return true
    } catch (failure) {
      if (toApiError(failure).code === 'RESPONSIBLE_INVALID') {
        // A second refusal stays in the dialog
        if (needsResponsible.value) error.value = 'Escolha um responsável ativo (administrador ou estoquista).'
        needsResponsible.value = true
      } else {
        needsResponsible.value = false
        error.value = occurrenceError(failure)
      }
      return false
    }
  }

  return { start, pending: mutation.isPending, error, needsResponsible }
}
