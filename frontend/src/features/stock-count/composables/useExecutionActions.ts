import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { stockCountKeys } from '../constants'

const NETWORK_MESSAGE = 'Não foi possível concluir a ação. Verifique sua conexão e tente novamente.'

/**
 * An action on an execution (§10): every one invalidates ['stock-count'], success or not, so the
 * screen shows the situation of now (EXECUTION_STATUS_INVALID, NOT_RESPONSIBLE). `messages` maps the
 * codes of the action; the state codes keep the text of the server.
 */
export function useExecutionAction<A extends unknown[]>(run: (...args: A) => Promise<unknown>, messages: Record<string, string> = {}) {
  const client = useQueryClient()
  const error = ref<string | null>(null)
  /** The code of the last failure, for the screens that react to one (ITEMS_PENDING). */
  const code = ref<string | null>(null)

  const mutation = useMutation({
    mutationFn: (args: A) => run(...args),
    onSettled: () => client.invalidateQueries({ queryKey: stockCountKeys.all }),
  })

  async function perform(...args: A): Promise<boolean> {
    error.value = null
    code.value = null
    try {
      await mutation.mutateAsync(args)
      return true
    } catch (failure) {
      const apiError = toApiError(failure)
      code.value = apiError.code
      if (apiError.code in messages) error.value = messages[apiError.code]!
      else if (apiError.code === 'EXECUTION_STATUS_INVALID' || apiError.code === 'NOT_RESPONSIBLE') error.value = apiError.message
      else if (apiError.code === 'EXECUTION_NOT_FOUND') error.value = 'Contagem não encontrada.'
      else error.value = NETWORK_MESSAGE
      return false
    }
  }

  return { perform, pending: mutation.isPending, error, code }
}
