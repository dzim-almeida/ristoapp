import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed } from 'vue'

import { toApiError, type ApiError } from '@/shared/api/errors'

import { productionKeys } from '../constants'
import { isPinError } from '@/shared/composables/usePinErrors'
import type { CancellationPayload, ClosedOrder, CompletionPayload, OperatorIdentity } from '../types'
import { useProductionApi } from './useProductionApi'

/** What a dialog does after a refused closing (Production 06 §10). */
export interface CloseFeedback {
  /** Message in the dialog. */
  alert: string | null
  /** One line per item short of stock (INSUFFICIENT_STOCK details). */
  details: string[]
  /** API errors on the dialog fields. */
  fields: Partial<
    Record<'actualQuantity' | 'justification' | 'category' | 'conservationMode' | 'portionQuantity' | 'portionUnit' | 'portionCount', string>
  >
  /** RECIPE_WITHOUT_SHELF_LIFE on an order from before the lots: the alert links the recipe. */
  recipeLink: boolean
  /** The order is no longer pending (a race): the dialog closes and the page says why. */
  closeWith: string | null
  /** The order is gone. */
  notFound: boolean
  /** The order changed under the dialog: reload it (ORDER_HAS_LABEL_USES). */
  reload?: boolean
  /** A refusal of the PIN on the device (Production 19): the dialog stays on the identification. */
  pin?: ApiError | null
}

const FIELDS: Record<string, keyof CloseFeedback['fields']> = {
  actual_quantity: 'actualQuantity',
  justification: 'justification',
  category: 'category',
  conservation_mode_id: 'conservationMode',
  'portioning.portion_quantity': 'portionQuantity',
  'portioning.portion_unit': 'portionUnit',
  'portioning.portion_count': 'portionCount',
}

export function toCloseFeedback(error: ApiError): CloseFeedback {
  const feedback: CloseFeedback = { alert: null, details: [], fields: {}, closeWith: null, notFound: false, recipeLink: false }
  if (isPinError(error)) return { ...feedback, pin: error }
  switch (error.code) {
    case 'INSUFFICIENT_STOCK':
      return { ...feedback, alert: error.message, details: Object.values(error.fields) }
    case 'ORDER_HAS_LABEL_USES':
      // Readings came in after the dialog opened: the list reloads to give them back (C11)
      return { ...feedback, alert: 'Devolva as etiquetas lidas nesta ordem antes de cancelar.', reload: true }
    case 'RECIPE_WITHOUT_SHELF_LIFE':
      return { ...feedback, alert: error.message, recipeLink: true }
    case 'CONSERVATION_MODE_NOT_ALLOWED':
    case 'PORTION_UNIT_NOT_COMPATIBLE':
    case 'PORTIONING_EXCEEDS_YIELD':
    case 'LABEL_LIMIT_EXCEEDED':
    case 'VALIDATION_ERROR': {
      for (const [field, message] of Object.entries(error.fields)) {
        const target = FIELDS[field]
        if (target) feedback.fields[target] = message
      }
      if (Object.keys(feedback.fields).length > 0) return feedback
      return { ...feedback, alert: error.message }
    }
    case 'ORDER_NOT_PENDING':
      return { ...feedback, closeWith: error.message }
    case 'ORDER_NOT_FOUND':
      return { ...feedback, notFound: true }
    default:
      return { ...feedback, alert: error.message }
  }
}

/** A completion answers its lot: the labels preview opens on it (Production 10 D3). */
export type CloseResult = { notice: string; closed: ClosedOrder | null } | { feedback: CloseFeedback }

/**
 * Completes or cancels an order (Production 06 §8). Success or refusal, the production and stock
 * screens reload: the closing, or someone else's, changed lots and balances.
 */
export function useCloseOrder() {
  const { api, key } = useProductionApi()
  const queryClient = useQueryClient()
  const reload = () => {
    void queryClient.invalidateQueries({ queryKey: key(productionKeys.all) })
    void queryClient.invalidateQueries({ queryKey: key(['inventory']) })
  }
  const completion = useMutation({
    mutationFn: ({ id, payload, operator }: { id: string; payload: CompletionPayload; operator?: OperatorIdentity }) =>
      operator ? api.completeOrder(id, payload, operator) : api.completeOrder(id, payload),
  })
  const cancellation = useMutation({
    mutationFn: ({ id, payload, operator }: { id: string; payload: CancellationPayload; operator?: OperatorIdentity }) =>
      operator ? api.cancelOrder(id, payload, operator) : api.cancelOrder(id, payload),
  })

  async function run(action: () => Promise<ClosedOrder>, notice: string): Promise<CloseResult> {
    try {
      const closed = await action()
      reload()
      return { notice, closed }
    } catch (error) {
      const feedback = toCloseFeedback(toApiError(error))
      // The balances or the order changed under the dialog
      if (feedback.details.length > 0 || feedback.closeWith || feedback.notFound || feedback.recipeLink || feedback.reload) reload()
      return { feedback }
    }
  }

  return {
    // The operator: who confirms with the PIN on the device (Production 19); never in the app
    complete: (id: string, payload: CompletionPayload, operator?: OperatorIdentity) =>
      run(() => completion.mutateAsync({ id, payload, operator }), 'Produção concluída.'),
    cancel: (id: string, payload: CancellationPayload, operator?: OperatorIdentity) =>
      run(
        () => cancellation.mutateAsync({ id, payload, operator }),
        // Nothing was reserved (count decision 88)
        payload.kind === 'loss' ? 'Perda registrada.' : 'Produção cancelada.',
      ),
    isPending: computed(() => completion.isPending.value || cancellation.isPending.value),
  }
}
