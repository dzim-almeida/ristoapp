import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed } from 'vue'

import { toApiError, type ApiError } from '@/shared/api/errors'

import { MANUAL_MOVEMENT_GONE, SUPPLIER_GONE_MESSAGE, SUPPLIER_INACTIVE_MESSAGE } from '../constants'
import { RECEIVED_AT_IN_FUTURE, type MovementFormValues } from '../schemas/movement-form.schema'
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
  /** A semi-prepared item with a lot: the panel links to the lots (Transactions 21 §11). */
  semiLots: boolean
  /** The supplier is not usable any more: the panel goes back to "Sem fornecedor" (Transactions 23). */
  dropSupplier: boolean
  /** ...and reads the suppliers of the item again. */
  reloadSuppliers: boolean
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
  reason: 'reason',
  notes: 'notes',
  received_at: 'receivedDate',
  supplier_id: 'supplierId',
}

export function toMovementFeedback(error: ApiError): MovementFeedback {
  const feedback: MovementFeedback = { alert: null, fields: {}, dropItem: false, dropPackage: false, reloadItem: false, semiLots: false, dropSupplier: false, reloadSuppliers: false }
  switch (error.code) {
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
      // The search offers raw items only: only a stale screen gets here (J03)
      return { ...feedback, alert: 'Produzido entra pela produção. Escolha um insumo comprado ou de revenda.', dropItem: true }
    case 'RECEIVED_AT_IN_FUTURE':
      return { ...feedback, fields: { receivedDate: RECEIVED_AT_IN_FUTURE } }
    case 'MANUAL_MOVEMENT_NOT_ALLOWED':
      return { ...feedback, alert: MANUAL_MOVEMENT_GONE }
    case 'SEMI_LOT_MANUAL_NOT_ALLOWED':
      // A semi-prepared item leaves only its "Sem lote" by hand: the lots are where its labels are
      return { ...feedback, alert: error.message, semiLots: true }
    // The supplier was unlinked, inactivated or deleted after the drawer read the list (Transactions 23 §10)
    case 'SUPPLIER_NOT_LINKED':
      return { ...feedback, fields: { supplierId: error.message }, dropSupplier: true, reloadSuppliers: true }
    case 'SUPPLIER_INACTIVE':
      return { ...feedback, fields: { supplierId: SUPPLIER_INACTIVE_MESSAGE }, dropSupplier: true, reloadSuppliers: true }
    case 'SUPPLIER_NOT_FOUND':
      return { ...feedback, fields: { supplierId: SUPPLIER_GONE_MESSAGE }, dropSupplier: true, reloadSuppliers: true }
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
