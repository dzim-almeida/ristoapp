import { useQueryClient } from '@tanstack/vue-query'
import { ref, type Ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { RECEIPT_CANCELLED_NOTICE, RECEIPT_CORRECTED_NOTICE, purchasingKeys } from '../constants'
import { purchaseService } from '../service'
import type { ActionFeedback, Purchase, PurchaseItem } from '../types'
import { toActionFeedback, toCorrectBody } from '../utils'
import type { ActionResult } from './usePurchaseActions'

/** "Cancelar recebimento" and "Corrigir valor" of a received line (Purchasing 09 §8.5). */
export function useReceiptActions(purchaseId: Ref<string>, announce: (message: string, tone?: 'success' | 'danger') => void) {
  const queryClient = useQueryClient()
  const feedback = ref<ActionFeedback | null>(null)
  const submitting = ref<'cancel-receipt' | 'correct' | null>(null)
  /** After SUPPLIER_NOT_LINKED/INACTIVE the correction offers "Corrigir sem fornecedor". */
  const supplierProblem = ref(false)

  async function run(kind: 'cancel-receipt' | 'correct', call: () => Promise<Purchase>, notice: string): Promise<ActionResult> {
    submitting.value = kind
    feedback.value = null
    try {
      const saved = await call()
      queryClient.setQueryData(purchasingKeys.purchase(purchaseId.value), saved)
      void queryClient.invalidateQueries({ queryKey: purchasingKeys.all, refetchType: 'none' })
      announce(notice)
      supplierProblem.value = false
      return 'ok'
    } catch (error) {
      const current = toActionFeedback(toApiError(error))
      feedback.value = current
      if (current.supplierProblem) supplierProblem.value = true
      if (current.gone || current.notFound) {
        void queryClient.invalidateQueries({ queryKey: purchasingKeys.purchase(purchaseId.value) })
        if (current.gone) {
          announce(current.gone, 'danger')
          return 'gone'
        }
      }
      return 'error'
    } finally {
      submitting.value = null
    }
  }

  return {
    feedback,
    submitting,
    supplierProblem,
    cancelReceipt: (item: PurchaseItem, form: { reason: string; password: string }) =>
      run(
        'cancel-receipt',
        () => purchaseService.cancelReceipt(purchaseId.value, item.id, { reason: form.reason.trim(), password: form.password }),
        RECEIPT_CANCELLED_NOTICE,
      ),
    correctReceipt: (item: PurchaseItem, form: { quantity: string; totalValue: string; withoutSupplier: boolean; reason: string; password: string }) =>
      run(
        'correct',
        () => purchaseService.correctReceipt(purchaseId.value, item.id, toCorrectBody(item.receipt!, form, item.item.unit, item.supplier !== null)),
        RECEIPT_CORRECTED_NOTICE,
      ),
    reset: () => {
      feedback.value = null
      supplierProblem.value = false
    },
  }
}
