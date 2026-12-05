import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { toApiError, type ApiError } from '@/shared/api/errors'

import { LOSS_CLOSED, LOSS_FUTURE, LOSS_NOT_YOURS, movementsKeys } from '../constants'
import { declaredLossesService } from '../service'
import type { DeclareLossPayload, LossesQuery, SavedLoss, UpdateLossPayload } from '../types'

/**
 * A page of the losses tab. The admin flag is in the key: the API answers another schema to each
 * role (Stock-Count 27 §4), and a role change must not reuse the other's rows.
 */
export function useDeclaredLosses(query: Ref<LossesQuery>, admin: Ref<boolean>) {
  return useQuery({
    queryKey: computed(() => movementsKeys.losses(query.value, admin.value)),
    queryFn: () => declaredLossesService.listLosses(query.value),
    placeholderData: keepPreviousData,
  })
}

/** The cards of the tab and the people of the filter (Stock-Count 27 D6). */
export function useLossesSummary(admin: Ref<boolean>) {
  return useQuery({
    queryKey: computed(() => movementsKeys.lossesSummary(admin.value)),
    queryFn: () => declaredLossesService.getSummary(),
  })
}

/** What the dialog shows after a refused write. */
export interface LossFeedback {
  alert: string | null
  fields: Partial<Record<'itemId' | 'quantity' | 'unit' | 'when', string>>
}

const FIELDS: Record<string, keyof LossFeedback['fields']> = {
  item_id: 'itemId',
  quantity: 'quantity',
  unit: 'unit',
  occurred_at: 'when',
}

export function toLossFeedback(error: ApiError): LossFeedback {
  const feedback: LossFeedback = { alert: null, fields: {} }
  switch (error.code) {
    case 'DECLARED_LOSS_IN_FUTURE':
      return { ...feedback, fields: { when: LOSS_FUTURE } }
    case 'DECLARED_LOSS_NOT_YOURS':
      return { ...feedback, alert: LOSS_NOT_YOURS }
    case 'DECLARED_LOSS_CLOSED':
      return { ...feedback, alert: LOSS_CLOSED }
    case 'DECLARED_LOSS_QUANTITY_INVALID':
      return { ...feedback, fields: { quantity: error.message } }
    case 'DECLARED_LOSS_RAW_ONLY':
    case 'DECLARED_LOSS_NOT_FOUND':
    case 'ITEM_NOT_FOUND':
    case 'ITEM_INACTIVE':
    case 'FORBIDDEN_ROLE':
      return { ...feedback, alert: error.message }
    case 'UNIT_NOT_ALLOWED':
    case 'VALIDATION_ERROR': {
      for (const [apiField, message] of Object.entries(error.fields)) {
        const field = FIELDS[apiField]
        if (field) feedback.fields[field] ??= message
      }
      return Object.keys(feedback.fields).length > 0 ? feedback : { ...feedback, alert: error.message }
    }
    default:
      return { ...feedback, alert: 'Não foi possível salvar a perda. Tente novamente.' }
  }
}

export type LossWrite = { kind: 'declare'; payload: DeclareLossPayload } | { kind: 'update'; lossId: string; payload: UpdateLossPayload }

/** Declares or corrects; the stock screens and the tab reload (everything under 'inventory'). */
export function useSaveLoss() {
  const queryClient = useQueryClient()
  const mutation = useMutation({
    mutationFn: (write: LossWrite) =>
      write.kind === 'declare'
        ? declaredLossesService.declare(write.payload)
        : declaredLossesService.update(write.lossId, write.payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['inventory'] }),
  })

  async function save(write: LossWrite): Promise<{ loss: SavedLoss } | { feedback: LossFeedback }> {
    try {
      return { loss: await mutation.mutateAsync(write) }
    } catch (error) {
      return { feedback: toLossFeedback(toApiError(error)) }
    }
  }

  return { save, isPending: computed(() => mutation.isPending.value) }
}

/** Cancels a loss: it stays in the tab as "Cancelada" (Inventory 29 D3). */
export function useCancelLoss() {
  const queryClient = useQueryClient()
  const mutation = useMutation({
    mutationFn: (lossId: string) => declaredLossesService.cancel(lossId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['inventory'] }),
  })

  async function cancel(lossId: string): Promise<{ ok: true } | { error: string }> {
    try {
      await mutation.mutateAsync(lossId)
      return { ok: true }
    } catch (error) {
      return { error: toLossFeedback(toApiError(error)).alert ?? 'Não foi possível cancelar a perda. Tente novamente.' }
    }
  }

  return { cancel, isPending: computed(() => mutation.isPending.value) }
}
