import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { ref } from 'vue'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'
import { occurrenceError } from '../utils'

/** "Cancelar o dia" (D6): the startable date of the routine is recorded as cancelled. */
export function useCancelDay() {
  const client = useQueryClient()
  const error = ref<string | null>(null)

  const mutation = useMutation({
    mutationFn: ({ routineId, date, reason }: { routineId: string; date: string; reason: string }) =>
      stockCountService.cancelDay(routineId, date, reason),
    // Success or a state error: the routine is read again (§10)
    onSettled: () => client.invalidateQueries({ queryKey: stockCountKeys.all }),
  })

  /** The notice, or null with the error set. */
  async function cancel(routineId: string, date: string, reason: string): Promise<string | null> {
    error.value = null
    try {
      await mutation.mutateAsync({ routineId, date, reason: reason.trim() })
      return 'Dia cancelado.'
    } catch (failure) {
      error.value = occurrenceError(failure)
      return null
    }
  }

  return { cancel, pending: mutation.isPending, error }
}
