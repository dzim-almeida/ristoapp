import { useQueryClient } from '@tanstack/vue-query'
import { ref } from 'vue'
import { useRouter } from 'vue-router'

import { CONFIRM_FAILED, POSTING_ROUTE_NAME, salesKeys, STOCK_COUNT_KEY } from '../constants'
import { salesService } from '../service'
import { usePostingDraftStore } from '../store'
import type { PostingRequest } from '../types'
import { toPostingError, type PostingError } from './usePostingPreview'

/**
 * "Lançar vendas" (Sales 37 §7.4): one request at a time (a double click posts once, decision 23); on
 * success the stock, the movements and the counts are read again, the mode posted is cleared and the
 * detail opens (D3, D4).
 */
export function useConfirmPosting() {
  const router = useRouter()
  const queryClient = useQueryClient()
  const draft = usePostingDraftStore()

  /** While the request is out: the page is not left. */
  const sending = ref(false)
  const error = ref<PostingError | null>(null)

  async function confirm(body: PostingRequest): Promise<void> {
    if (sending.value) return
    sending.value = true
    error.value = null
    try {
      const posting = await salesService.confirmPosting(body)
      void queryClient.invalidateQueries({ queryKey: salesKeys.all })
      // The balance, the stock cards and the movements (['inventory', 'movements'])
      void queryClient.invalidateQueries({ queryKey: ['inventory'] })
      // A new sale changes the CMV % of the counts
      void queryClient.invalidateQueries({ queryKey: STOCK_COUNT_KEY })
      draft.resetSource(body.source)
      sending.value = false
      await router.replace({ name: POSTING_ROUTE_NAME, params: { postingId: posting.id }, state: { confirmed: posting.code } })
    } catch (failure) {
      error.value = toPostingError(failure, CONFIRM_FAILED)
    } finally {
      sending.value = false
    }
  }

  function clearError(): void {
    error.value = null
  }

  return { sending, error, confirm, clearError }
}
