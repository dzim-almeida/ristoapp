import { useQueryClient } from '@tanstack/vue-query'
import { ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { ALREADY_REVERSED, POSTING_GONE, REVERSE_FAILED, salesKeys } from '../constants'
import { REVERSAL_REASON_SHORT, type ReversalPayload } from '../schemas/reversal.schema'
import { salesService } from '../service'
import type { PostingDetail } from '../types'

/** What the dialog does after a refused cancellation (Sales 21 §7). */
export interface ReverseFeedback {
  alert: string | null
  fields: Partial<Record<'reason', string>>
  /** The posting is gone: the dialog closes and the page says why. */
  closeWith: string | null
}

export function toReverseFeedback(failure: unknown): ReverseFeedback {
  const error = toApiError(failure)
  const feedback: ReverseFeedback = { alert: null, fields: {}, closeWith: null }
  switch (error.code) {
    // Said in the dialog; the posting reloads behind it (§7)
    case 'POSTING_ALREADY_REVERSED':
      return { ...feedback, alert: ALREADY_REVERSED }
    case 'POSTING_NOT_FOUND':
      return { ...feedback, closeWith: POSTING_GONE }
    case 'VALIDATION_ERROR':
      if (error.fields.reason) return { ...feedback, fields: { reason: REVERSAL_REASON_SHORT } }
      return { ...feedback, alert: REVERSE_FAILED }
    default:
      return { ...feedback, alert: REVERSE_FAILED }
  }
}

/**
 * "Cancelar lançamento" (Sales 21): only the justification; the stock does not change, so only the
 * sales reload (and the counts, which compare with them).
 */
export function useReversePosting() {
  const queryClient = useQueryClient()
  const reversing = ref(false)

  const reload = () => {
    void queryClient.invalidateQueries({ queryKey: salesKeys.all })
    // The count reports leave this posting out: written as text, a feature never imports another
    void queryClient.invalidateQueries({ queryKey: ['stock-count'] })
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
      if (feedback.closeWith || feedback.alert === ALREADY_REVERSED) reload()
      return { feedback }
    } finally {
      reversing.value = false
    }
  }

  return { reversing, reverse }
}
