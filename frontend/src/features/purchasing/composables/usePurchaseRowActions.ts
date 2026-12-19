import { useQueryClient } from '@tanstack/vue-query'
import { computed, ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { DRAFT_ALREADY_GONE_NOTICE, DRAFT_ALREADY_PLACED_NOTICE, PURCHASE_DISCARDED_NOTICE, purchasingKeys } from '../constants'
import { purchaseService } from '../service'
import type { PurchaseListEntry } from '../types'
import { usePurchaseActions } from './usePurchaseActions'

type Announce = (message: string, tone?: 'success' | 'danger') => void

/**
 * "Descartar rascunho" and "Cancelar compra" from the menu ⋯ of a row (Purchasing 18 §8.4): the row picks the
 * purchase, the dialogs and the errors are the ones of the draft (Purchasing 06) and of the closing (Purchasing 09).
 */
export function usePurchaseRowActions(announce: Announce) {
  const queryClient = useQueryClient()
  const target = ref<PurchaseListEntry | null>(null)
  const discardOpen = ref(false)
  const cancelOpen = ref(false)
  const discarding = ref(false)
  const targetId = computed(() => target.value?.id ?? '')
  const cancelling = usePurchaseActions(targetId, announce)

  const busy = computed(() => discarding.value || cancelling.submitting.value !== null)

  /** The list and the cards read again after any answer: what the server holds is the truth. */
  const refresh = () => void queryClient.invalidateQueries({ queryKey: purchasingKeys.all })

  function askDiscard(entry: PurchaseListEntry): void {
    target.value = entry
    discardOpen.value = true
  }

  function askCancel(entry: PurchaseListEntry): void {
    target.value = entry
    cancelling.clearFeedback()
    cancelOpen.value = true
  }

  async function discard(): Promise<void> {
    const entry = target.value
    if (!entry) return
    discarding.value = true
    try {
      await purchaseService.discardPurchase(entry.id)
      queryClient.removeQueries({ queryKey: purchasingKeys.purchase(entry.id) })
      announce(PURCHASE_DISCARDED_NOTICE)
    } catch (error) {
      const failure = toApiError(error)
      if (failure.code === 'PURCHASE_NOT_DRAFT') announce(DRAFT_ALREADY_PLACED_NOTICE, 'danger')
      else if (failure.code === 'PURCHASE_NOT_FOUND') announce(DRAFT_ALREADY_GONE_NOTICE)
      else announce(failure.message, 'danger')
    } finally {
      discarding.value = false
      discardOpen.value = false
      refresh()
    }
  }

  async function cancel(reason: string): Promise<void> {
    const result = await cancelling.cancel(reason)
    // The dialog stays open only while it shows an error of its own (the reason, a refusal); a vanished purchase closes it
    const vanished = cancelling.feedback.value?.notFound ?? false
    if (result !== 'error' || vanished) {
      cancelOpen.value = false
      if (vanished) announce('Esta compra não foi encontrada. Ela pode ter sido descartada.', 'danger')
      refresh()
    }
  }

  return {
    target,
    discardOpen,
    cancelOpen,
    busy,
    cancelFeedback: cancelling.feedback,
    cancelSubmitting: computed(() => cancelling.submitting.value === 'cancel'),
    discarding,
    askDiscard,
    askCancel,
    discard,
    cancel,
  }
}
