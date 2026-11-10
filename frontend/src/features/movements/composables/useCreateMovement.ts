import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed } from 'vue'

import { toApiError, type ApiError } from '@/shared/api/errors'

import type { MovementFormValues } from '../schemas/movement-form.schema'
import { movementsService } from '../service'
import type { CreateMovementPayload, Movement } from '../types'

/** What the panel shows after a refused request (§5). */
export interface MovementFeedback {
  /** Message above the form (network, inactive item...); null when it is about fields. */
  alert: string | null
  /** Errors by form field. */
  fields: Partial<Record<keyof MovementFormValues, string>>
  /** The item is gone or inactive: the panel unselects it. */
  dropItem: boolean
  /** The package is gone or inactive: the panel goes back to the stock unit (Transactions 09 §10). */
  dropPackage: boolean
  /** The balance changed: the panel reloads the item (INSUFFICIENT_STOCK, INSUFFICIENT_FREE_STOCK). */
  reloadItem: boolean
}

// API field → form field (Transactions 02 §4.1)
const FIELDS: Record<string, keyof MovementFormValues> = {
  item_id: 'itemId',
  quantity: 'quantity',
  unit: 'unit',
  package_id: 'packageId',
  cost: 'cost',
  'cost.total_value': 'cost',
  'cost.unit_price': 'cost',
  unit_price: 'cost',
  direction: 'direction',
  reason: 'reason',
  notes: 'notes',
  lot_id: 'lotId',
}

export function toMovementFeedback(error: ApiError): MovementFeedback {
  const feedback: MovementFeedback = { alert: null, fields: {}, dropItem: false, dropPackage: false, reloadItem: false }
  switch (error.code) {
    case 'INSUFFICIENT_STOCK':
    // The free stock changed under a reservation (Inventory 14): same treatment
    case 'INSUFFICIENT_FREE_STOCK':
      return { ...feedback, fields: { quantity: error.message }, reloadItem: true }
    // The separated and the expired stock do not leave here (decisions 62 and 66)
    case 'SEPARATED_STOCK_LOCKED':
    case 'EXPIRED_STOCK_ONLY':
    case 'INSUFFICIENT_STORED_STOCK':
      return { ...feedback, fields: { quantity: error.message }, reloadItem: true }
    case 'LOT_NOT_FOUND':
    case 'LOT_ITEM_MISMATCH':
    case 'LOT_EXPIRED':
    case 'LOT_DEPLETED':
      return { ...feedback, fields: { lotId: error.message }, reloadItem: true }
    case 'ITEM_INACTIVE':
      return { ...feedback, alert: 'Este insumo está inativo. Reative-o antes de continuar.', dropItem: true }
    case 'ITEM_NOT_FOUND':
      return { ...feedback, alert: 'Este insumo não existe mais.', dropItem: true }
    case 'PACKAGE_NOT_FOUND':
      return { ...feedback, alert: 'Esta embalagem não existe mais. Escolha outra.', dropPackage: true, reloadItem: true }
    case 'PACKAGE_INACTIVE':
      return { ...feedback, fields: { packageId: error.message }, dropPackage: true, reloadItem: true }
    case 'FORBIDDEN_ROLE':
      return { ...feedback, alert: 'Seu acesso mudou. Recarregue a página.' }
    case 'SEMI_PREPARED_PURCHASE_NOT_ALLOWED':
      // The card is already disabled: only a stale screen gets here (Inventory 13 §6.4)
      return { ...feedback, alert: error.message }
    case 'UNIT_NOT_ALLOWED':
    case 'PACKAGE_QUANTITY_NOT_EXACT':
    case 'VALIDATION_ERROR': {
      for (const [apiField, message] of Object.entries(error.fields)) {
        const field = FIELDS[apiField]
        if (field) feedback.fields[field] ??= message
      }
      if (Object.keys(feedback.fields).length > 0) return feedback
      return { ...feedback, alert: error.message }
    }
    default:
      return { ...feedback, alert: 'Não foi possível registrar o lançamento. Tente novamente.' }
  }
}

/** Sends a movement; on success the stock and movements queries reload (§7.2, D1 of Transactions 05). */
export function useCreateMovement() {
  const queryClient = useQueryClient()
  const mutation = useMutation({
    mutationFn: (payload: CreateMovementPayload) => movementsService.createMovement(payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['inventory'] }),
  })

  async function submit(payload: CreateMovementPayload): Promise<{ movement: Movement } | { feedback: MovementFeedback }> {
    try {
      return { movement: await mutation.mutateAsync(payload) }
    } catch (error) {
      return { feedback: toMovementFeedback(toApiError(error)) }
    }
  }

  // The confirm button stays disabled while sending: a double click sends once (decision 28)
  return { submit, isPending: computed(() => mutation.isPending.value) }
}
