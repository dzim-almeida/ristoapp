import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { stockCountKeys } from '../constants'
import type { ReverseCountBody } from '../schemas/review-actions.schema'
import { stockCountService } from '../service'

/** The refusals of the reversal (F09): nothing was undone. */
export const REFUSAL_CODES = ['COUNT_SUPERSEDED', 'COUNT_REVERSAL_LABELS', 'COUNT_REVERSAL_BALANCE'] as const
export type RefusalCode = (typeof REFUSAL_CODES)[number]

/** One group of F09: the code of the refusal and the lines the API named. */
export interface ReversalRefusal {
  code: RefusalCode
  lines: string[]
}

const TRY_AGAIN = 'Não foi possível estornar agora. Tente novamente.'

/**
 * "Estornar contagem" (Stock-Count 20 §7): the execution, its result and its trail read again on
 * success and on every failure. The password never stays in the mutation cache (gcTime 0).
 */
export function useReverseExecution() {
  const client = useQueryClient()
  const mutation = useMutation({
    mutationFn: ({ id, body }: { id: string; body: ReverseCountBody }) => stockCountService.reverseExecution(id, body),
    gcTime: 0,
    onSettled: () => client.invalidateQueries({ queryKey: stockCountKeys.all }),
  })
  /** In the dialog, outside any field. */
  const error = ref<string | null>(null)
  const passwordError = ref<string | null>(null)
  /** F09: the dialog turns into the list of refusals. */
  const refusal = ref<ReversalRefusal | null>(null)

  function reset(): void {
    error.value = null
    passwordError.value = null
    refusal.value = null
  }

  async function reverse(id: string, body: ReverseCountBody): Promise<boolean> {
    reset()
    try {
      await mutation.mutateAsync({ id, body })
      return true
    } catch (thrown) {
      const apiError = toApiError(thrown)
      if (apiError.code === 'INVALID_PASSWORD') passwordError.value = 'Senha incorreta.'
      else if (apiError.code === 'COUNT_ALREADY_REVERSED') error.value = 'Esta contagem já foi estornada.'
      else if ((REFUSAL_CODES as readonly string[]).includes(apiError.code))
        refusal.value = { code: apiError.code as RefusalCode, lines: apiError.details.map((detail) => detail.message) }
      else if (apiError.code === 'EXECUTION_STATUS_INVALID' || apiError.code === 'EXECUTION_NOT_FOUND') error.value = apiError.message
      else error.value = TRY_AGAIN
      return false
    }
  }

  return { reverse, reset, pending: mutation.isPending, error, passwordError, refusal }
}
