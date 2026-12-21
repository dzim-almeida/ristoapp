import { useQueryClient } from '@tanstack/vue-query'
import { computed, ref, type Ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { DELIVERY_SAVED_NOTICE, PURCHASE_COMPLETED_NOTICE, PURCHASE_NOT_PLACED_NOTICE, purchasingKeys } from '../constants'
import { purchaseService } from '../service'
import type { DeliveryFeedback, DeliveryLineValues, PurchaseItem, SupplierOrder } from '../types'
import { toDeliveryBody, toDeliveryErrors } from '../utils'

export interface SubmitDelivery {
  order: SupplierOrder
  items: PurchaseItem[]
  lines: DeliveryLineValues[]
  when: { date: string; time: string }
  withoutSupplier: boolean
}

/**
 * Sends one delivery (Purchasing 08 §8.5). On success the answer replaces the cache and the notice says what happened;
 * on a refusal `feedback` says where to show it and the typed data stays.
 */
export function useReceiveDelivery(purchaseId: Ref<string>, announce: (message: string, tone?: 'success' | 'danger') => void) {
  const queryClient = useQueryClient()
  const feedback = ref<DeliveryFeedback | null>(null)
  const submitting = ref(false)

  /** The refusal belongs to the open modal: the date field or a general alert (the rest sends the user back to the card). */
  const keepModalOpen = computed(() => {
    const current = feedback.value
    if (!current) return false
    const elsewhere =
      Object.keys(current.lines).length > 0 || current.card !== null || current.supplierProblem !== null || current.mismatch || current.notPlaced || current.notFound
    return !elsewhere && (current.modal !== null || current.when !== null)
  })

  /** true: the delivery was saved. */
  async function submit(input: SubmitDelivery): Promise<boolean> {
    submitting.value = true
    feedback.value = null
    const body = toDeliveryBody(input.order, input.items, input.lines, input.when, input.withoutSupplier)
    try {
      const saved = await purchaseService.receiveDelivery(purchaseId.value, body)
      queryClient.setQueryData(purchasingKeys.purchase(purchaseId.value), saved)
      void queryClient.invalidateQueries({ queryKey: purchasingKeys.all, refetchType: 'none' })
      announce(saved.status === 'completed' ? PURCHASE_COMPLETED_NOTICE : DELIVERY_SAVED_NOTICE)
      return true
    } catch (error) {
      feedback.value = toDeliveryErrors(
        toApiError(error),
        body.received.map((each) => each.purchase_item_id),
      )
      if (feedback.value.notPlaced) {
        announce(PURCHASE_NOT_PLACED_NOTICE, 'danger')
        void queryClient.invalidateQueries({ queryKey: purchasingKeys.purchase(purchaseId.value) })
      }
      if (feedback.value.notFound) void queryClient.invalidateQueries({ queryKey: purchasingKeys.purchase(purchaseId.value) })
      return false
    } finally {
      submitting.value = false
    }
  }

  /** "Recarregar compra": the lines of the Pedido changed, read it again. */
  async function reload(): Promise<void> {
    feedback.value = null
    await queryClient.invalidateQueries({ queryKey: purchasingKeys.purchase(purchaseId.value) })
  }

  return { feedback, submitting, keepModalOpen, submit, reload, clearFeedback: () => (feedback.value = null) }
}
