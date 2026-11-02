import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed } from 'vue'

import { toApiError, type ApiError } from '@/shared/api/errors'

import { productionKeys } from '../constants'
import { productionService } from '../service'
import type { CancellationPayload } from '../types'

/** What a dialog does after a refused closing (Production 06 §10). */
export interface CloseFeedback {
  /** Message in the dialog. */
  alert: string | null
  /** One line per item short of stock (INSUFFICIENT_STOCK details). */
  details: string[]
  /** API errors on the dialog fields. */
  fields: Partial<Record<'actualQuantity' | 'justification' | 'category', string>>
  /** The order is no longer pending (a race): the dialog closes and the page says why. */
  closeWith: string | null
  /** The order is gone. */
  notFound: boolean
}

const FIELDS: Record<string, keyof CloseFeedback['fields']> = {
  actual_quantity: 'actualQuantity',
  justification: 'justification',
  category: 'category',
}

export function toCloseFeedback(error: ApiError): CloseFeedback {
  const feedback: CloseFeedback = { alert: null, details: [], fields: {}, closeWith: null, notFound: false }
  switch (error.code) {
    case 'INSUFFICIENT_STOCK':
      return { ...feedback, alert: error.message, details: Object.values(error.fields) }
    case 'ORDER_NOT_PENDING':
      return { ...feedback, closeWith: error.message }
    case 'ORDER_NOT_FOUND':
      return { ...feedback, notFound: true }
    case 'VALIDATION_ERROR': {
      for (const [field, message] of Object.entries(error.fields)) {
        const target = FIELDS[field]
        if (target) feedback.fields[target] = message
      }
      if (Object.keys(feedback.fields).length > 0) return feedback
      return { ...feedback, alert: error.message }
    }
    default:
      return { ...feedback, alert: error.message }
  }
}

export type CloseResult = { notice: string } | { feedback: CloseFeedback }

/**
 * Completes or cancels an order (Production 06 §8). Success or refusal, the production and stock
 * screens reload: the closing, or someone else's, changed balances and reservations.
 */
export function useCloseOrder() {
  const queryClient = useQueryClient()
  const reload = () => {
    void queryClient.invalidateQueries({ queryKey: productionKeys.all })
    void queryClient.invalidateQueries({ queryKey: ['inventory'] })
  }
  const completion = useMutation({
    mutationFn: ({ id, quantity }: { id: string; quantity: string }) => productionService.completeOrder(id, quantity),
  })
  const cancellation = useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: CancellationPayload }) => productionService.cancelOrder(id, payload),
  })

  async function run(action: () => Promise<unknown>, notice: string): Promise<CloseResult> {
    try {
      await action()
      reload()
      return { notice }
    } catch (error) {
      const feedback = toCloseFeedback(toApiError(error))
      // The balances or the order changed under the dialog
      if (feedback.details.length > 0 || feedback.closeWith || feedback.notFound) reload()
      return { feedback }
    }
  }

  return {
    complete: (id: string, quantity: string) =>
      run(() => completion.mutateAsync({ id, quantity }), 'Produção concluída.'),
    cancel: (id: string, payload: CancellationPayload) =>
      run(
        () => cancellation.mutateAsync({ id, payload }),
        payload.kind === 'loss' ? 'Perda registrada.' : 'Produção cancelada. A reserva foi liberada.',
      ),
    isPending: computed(() => completion.isPending.value || cancellation.isPending.value),
  }
}
