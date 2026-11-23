import { useQueryClient } from '@tanstack/vue-query'
import { ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { ALREADY_REVERSED, POSTING_GONE, REVERSE_FAILED, salesKeys } from '../constants'
import type { ReversalPayload } from '../schemas/reversal.schema'
import { salesService } from '../service'
import type { PostingDetail } from '../types'

/** What the dialog does after a refused reversal (§6). */
export interface ReverseFeedback {
  alert: string | null
  fields: Partial<Record<'reason' | 'password', string>>
  /** The posting changed elsewhere: the dialog closes and the page says why. */
  closeWith: string | null
}

export function toReverseFeedback(failure: unknown): ReverseFeedback {
  const error = toApiError(failure)
  const feedback: ReverseFeedback = { alert: null, fields: {}, closeWith: null }
  switch (error.code) {
    // 422, never 401: a wrong password is not an expired session (D3)
    case 'INVALID_PASSWORD':
      return { ...feedback, fields: { password: 'Senha incorreta.' } }
    case 'POSTING_ALREADY_REVERSED':
      return { ...feedback, closeWith: ALREADY_REVERSED }
    case 'POSTING_NOT_FOUND':
      return { ...feedback, closeWith: POSTING_GONE }
    case 'VALIDATION_ERROR':
      if (error.fields.reason) return { ...feedback, fields: { reason: 'A justificativa deve ter de 10 a 400 caracteres.' } }
      return { ...feedback, alert: REVERSE_FAILED }
    default:
      return { ...feedback, alert: REVERSE_FAILED }
  }
}

/**
 * "Confirmar estorno" (Sales 15 §8): the password goes only in the request (never in a cache);
 * success and an outdated posting reload the sales and the stock (D6).
 */
export function useReversePosting() {
  const queryClient = useQueryClient()
  const reversing = ref(false)

  const reload = () => {
    void queryClient.invalidateQueries({ queryKey: salesKeys.all })
    void queryClient.invalidateQueries({ queryKey: ['inventory'] })
  }

  async function reverse(postingId: string, payload: ReversalPayload): Promise<{ posting: PostingDetail } | { feedback: ReverseFeedback }> {
    if (reversing.value) return { feedback: { alert: null, fields: {}, closeWith: null } }
    reversing.value = true
    try {
      const posting = await salesService.reversePosting(postingId, payload)
      queryClient.setQueryData(salesKeys.posting(postingId), posting)
      reload()
      return { posting }
    } catch (failure) {
      const feedback = toReverseFeedback(failure)
      if (feedback.closeWith) reload()
      return { feedback }
    } finally {
      reversing.value = false
    }
  }

  return { reversing, reverse }
}
