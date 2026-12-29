import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed } from 'vue'

import { toApiError, type ApiError } from '@/shared/api/errors'

import { REVERSAL_PREVIEW_KEY } from '../constants'
import type { ReversalPayload } from '../schemas/reversal-form.schema'
import { movementsService } from '../service'
import type { Movement } from '../types'

/** What the dialog does after a refused reversal (§5). */
export interface ReversalFeedback {
  /** Message in the dialog (balance, inactive item, network...). */
  alert: string | null
  /** Errors by field; "password" also clears the password and focuses it. */
  fields: Partial<Record<'reason' | 'password', string>>
  /** The line is gone or already reversed: the dialog closes and the page says why. */
  closeWith: string | null
  /** The line can never be reversed (a production order's): confirm stays off and the list reloads. */
  blocked: boolean
}

export function toReversalFeedback(error: ApiError): ReversalFeedback {
  const feedback: ReversalFeedback = { alert: null, fields: {}, closeWith: null, blocked: false }
  switch (error.code) {
    case 'INVALID_PASSWORD':
      return { ...feedback, fields: { password: 'Senha incorreta.' } }
    case 'INSUFFICIENT_STOCK':
      return { ...feedback, alert: `${error.message} Corrija com um ajuste.` }
    case 'MOVEMENT_ALREADY_REVERSED':
      return { ...feedback, closeWith: 'Este lançamento já foi estornado.' }
    case 'MOVEMENT_NOT_FOUND':
      return { ...feedback, closeWith: 'Este lançamento não existe mais.' }
    case 'PRODUCTION_MOVEMENT_NOT_REVERSIBLE':
      // The line opened before the list knew it came from a production order (Transactions 12 §9.5)
      return { ...feedback, alert: error.message, blocked: true }
    case 'MOVEMENT_NOT_REVERSIBLE':
      return { ...feedback, alert: 'Este lançamento não pode ser estornado.' }
    case 'ITEM_INACTIVE':
      return { ...feedback, alert: 'Reative o insumo antes de estornar.' }
    case 'FORBIDDEN_ROLE':
      return { ...feedback, alert: 'Seu acesso mudou. Recarregue a página.' }
    case 'VALIDATION_ERROR': {
      if (error.fields.reason) feedback.fields.reason = error.fields.reason
      if (error.fields.password) feedback.fields.password = error.fields.password
      if (Object.keys(feedback.fields).length > 0) return feedback
      return { ...feedback, alert: error.message }
    }
    default:
      return { ...feedback, alert: 'Não foi possível estornar. Tente novamente.' }
  }
}

/**
 * Sends a reversal. The stock and movements queries reload on success and when the line
 * turned out gone or already reversed (the list must show it). The password never stays in
 * the mutation cache: the variables leave with the reset of each run.
 */
export function useReverseMovement() {
  const queryClient = useQueryClient()
  const mutation = useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: ReversalPayload }) => movementsService.reverseMovement(id, payload),
    gcTime: 0,
  })
  // The preview of a line just reversed would only answer 409: it is left out
  const reload = () =>
    queryClient.invalidateQueries({
      queryKey: ['inventory'],
      predicate: (query) => !query.queryKey.includes(REVERSAL_PREVIEW_KEY),
    })

  async function reverse(id: string, payload: ReversalPayload): Promise<{ reversal: Movement } | { feedback: ReversalFeedback }> {
    try {
      const reversal = await mutation.mutateAsync({ id, payload })
      void reload()
      return { reversal }
    } catch (error) {
      const feedback = toReversalFeedback(toApiError(error))
      if (feedback.closeWith || feedback.blocked) void reload()
      return { feedback }
    } finally {
      mutation.reset()
    }
  }

  return { reverse, isPending: computed(() => mutation.isPending.value) }
}
