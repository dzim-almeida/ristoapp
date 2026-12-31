import { useQueryClient } from '@tanstack/vue-query'
import { ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { CONFIRMATION_FAILED, POSTING_CHANGED, salesKeys, STOCK_COUNT_KEY } from '../constants'
import { salesService } from '../service'

/** The posting changed under the screen: it is read again (Sales 32 §9). */
const CHANGED_CODES = new Set(['POSTING_NOT_FOUND', 'POSTING_ALREADY_REVERSED'])

/** "O faturamento está certo" on a posting (Sales 31), as useConfirmOverlap. */
export function useConfirmValue() {
  const queryClient = useQueryClient()
  const confirming = ref(false)

  function reload(): void {
    void queryClient.invalidateQueries({ queryKey: salesKeys.all })
    // The CMV % of the counts waits for this revenue
    void queryClient.invalidateQueries({ queryKey: STOCK_COUNT_KEY })
  }

  /** Null when confirmed; otherwise what to say. */
  async function confirm(postingId: string): Promise<string | null> {
    confirming.value = true
    try {
      const posting = await salesService.confirmValue(postingId)
      queryClient.setQueryData(salesKeys.posting(postingId), posting)
      reload()
      return null
    } catch (failure) {
      if (!CHANGED_CODES.has(toApiError(failure).code)) return CONFIRMATION_FAILED
      reload()
      return POSTING_CHANGED
    } finally {
      confirming.value = false
    }
  }

  return { confirming, confirm }
}
