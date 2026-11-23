import { useQueryClient } from '@tanstack/vue-query'
import { ref } from 'vue'
import { useRouter } from 'vue-router'

import { CONFIRM_FAILED, POSTING_ROUTE_NAME, salesKeys } from '../constants'
import { salesService } from '../service'
import { usePostingDraftStore } from '../store'
import type { PostingRequest } from '../types'
import { toPostingError, type PostingError } from './usePostingPreview'

/**
 * "Confirmar lançamento" (Sales 14 §8): one request at a time (a double click posts once, decision
 * 23); on success the stock and the movements are read again, the draft goes and the result
 * replaces the review in the history (D3, D4).
 */
export function useConfirmPosting() {
  const router = useRouter()
  const queryClient = useQueryClient()
  const draft = usePostingDraftStore()

  const confirming = ref(false)
  const error = ref<PostingError | null>(null)

  async function confirm(body: PostingRequest): Promise<void> {
    if (confirming.value) return
    confirming.value = true
    error.value = null
    try {
      const posting = await salesService.confirmPosting(body)
      void queryClient.invalidateQueries({ queryKey: salesKeys.all })
      // The balance, the stock cards and the movements (['inventory', 'movements'])
      void queryClient.invalidateQueries({ queryKey: ['inventory'] })
      draft.reset()
      await router.replace({ name: POSTING_ROUTE_NAME, params: { postingId: posting.id }, state: { confirmed: posting.code } })
    } catch (failure) {
      error.value = toPostingError(failure, CONFIRM_FAILED)
    } finally {
      confirming.value = false
    }
  }

  return { confirming, error, confirm }
}
