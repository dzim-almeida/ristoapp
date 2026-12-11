import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { ref, shallowRef } from 'vue'

import { toApiError, type ApiError } from '@/shared/api/errors'

import { stockCountKeys } from '../constants'

export const NETWORK_MESSAGE = 'Não foi possível concluir a ação. Verifique sua conexão e tente novamente.'

/**
 * An action on an execution (§10): every one invalidates ['stock-count'], success or not, so the
 * screen shows the situation of now (EXECUTION_STATUS_INVALID, NOT_RESPONSIBLE). `messages` maps the
 * codes of the action; the state codes keep the text of the server.
 */
export function useExecutionAction<A extends unknown[], R = unknown>(
  run: (...args: A) => Promise<R>,
  messages: Record<string, string> = {},
  /** The text of a network or unknown failure. */
  fallback = NETWORK_MESSAGE,
  /** Mutation options; the validation with a password sets `gcTime: 0`, so it leaves the cache when the screen leaves. */
  options: { gcTime?: number } = {},
) {
  const client = useQueryClient()
  const error = ref<string | null>(null)
  /** The code of the last failure, for the screens that react to one (ITEMS_PENDING). */
  const code = ref<string | null>(null)
  /** The last failure itself, with its details (the names of MOVED_ITEMS_NOT_ACKNOWLEDGED). */
  const failure = ref<ApiError | null>(null)
  /** The answer of the last success (the correction created). */
  const result = shallowRef<R | null>(null)

  const mutation = useMutation({
    mutationFn: (args: A) => run(...args),
    ...options,
    onSettled: () => client.invalidateQueries({ queryKey: stockCountKeys.all }),
  })

  async function perform(...args: A): Promise<boolean> {
    error.value = null
    code.value = null
    failure.value = null
    try {
      result.value = await mutation.mutateAsync(args)
      return true
    } catch (thrown) {
      const apiError = toApiError(thrown)
      code.value = apiError.code
      failure.value = apiError
      if (apiError.code in messages) error.value = messages[apiError.code]!
      else if (apiError.code === 'EXECUTION_STATUS_INVALID' || apiError.code === 'NOT_RESPONSIBLE') error.value = apiError.message
      else if (apiError.code === 'EXECUTION_NOT_FOUND') error.value = 'Contagem não encontrada.'
      else error.value = fallback
      return false
    }
  }

  return { perform, pending: mutation.isPending, error, code, failure, result }
}
