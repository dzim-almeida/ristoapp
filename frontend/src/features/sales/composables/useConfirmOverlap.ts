import { useQueryClient } from '@tanstack/vue-query'
import { ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { POSTING_CHANGED, CONFIRMATION_FAILED, salesKeys, STOCK_COUNT_KEY } from '../constants'
import { salesService } from '../service'

/** The posting or the pair changed under the screen: it is read again (Sales 29 §9). */
const CHANGED_CODES = new Set(['OVERLAP_INVALID', 'POSTING_NOT_FOUND', 'POSTING_ALREADY_REVERSED'])

/** "São vendas diferentes" on the detail of a posting (Sales 27). */
export function useConfirmOverlap() {
  const queryClient = useQueryClient()
  const confirming = ref(false)

  function reload(): void {
    void queryClient.invalidateQueries({ queryKey: salesKeys.all })
    void queryClient.invalidateQueries({ queryKey: STOCK_COUNT_KEY })
  }

  /** Null when declared; otherwise what to say. */
  async function confirm(postingId: string, otherId: string): Promise<string | null> {
    confirming.value = true
    try {
      const posting = await salesService.confirmOverlap(postingId, [otherId])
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
