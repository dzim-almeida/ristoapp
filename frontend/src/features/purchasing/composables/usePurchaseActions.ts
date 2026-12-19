import { useQueryClient } from '@tanstack/vue-query'
import { ref, type Ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { PURCHASE_CANCELLED_NOTICE, PURCHASE_CLOSED_NOTICE, purchasingKeys } from '../constants'
import { purchaseService } from '../service'
import type { ActionFeedback, Purchase } from '../types'
import { toActionFeedback } from '../utils'

/** 'ok': done; 'gone': somebody changed the purchase (read again, message announced); 'error': the dialog stays open. */
export type ActionResult = 'ok' | 'gone' | 'error'

/** "Concluir compra" and "Cancelar compra" (Purchasing 09 §8.4). */
export function usePurchaseActions(purchaseId: Ref<string>, announce: (message: string, tone?: 'success' | 'danger') => void) {
  const queryClient = useQueryClient()
  const feedback = ref<ActionFeedback | null>(null)
  const submitting = ref<'close' | 'cancel' | null>(null)

  async function run(kind: 'close' | 'cancel', call: () => Promise<Purchase>, notice: string): Promise<ActionResult> {
    submitting.value = kind
    feedback.value = null
    try {
      const saved = await call()
      queryClient.setQueryData(purchasingKeys.purchase(purchaseId.value), saved)
      void queryClient.invalidateQueries({ queryKey: purchasingKeys.all, refetchType: 'none' })
      announce(notice)
      return 'ok'
    } catch (error) {
      const current = toActionFeedback(toApiError(error))
      if (current.gone || current.notFound) {
        void queryClient.invalidateQueries({ queryKey: purchasingKeys.purchase(purchaseId.value) })
        if (current.gone) announce(current.gone, 'danger')
        feedback.value = current
        return current.gone ? 'gone' : 'error'
      }
      feedback.value = current
      return 'error'
    } finally {
      submitting.value = null
    }
  }

  return {
    feedback,
    submitting,
    close: (reason: string) => run('close', () => purchaseService.closePurchase(purchaseId.value, reason), PURCHASE_CLOSED_NOTICE),
    cancel: (reason: string) => run('cancel', () => purchaseService.cancelPurchase(purchaseId.value, reason), PURCHASE_CANCELLED_NOTICE),
    clearFeedback: () => (feedback.value = null),
  }
}
