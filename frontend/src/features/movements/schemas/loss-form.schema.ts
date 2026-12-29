// Values, validation and bodies of the declared loss dialog (B07 and H03, Transactions 20 §5.5).
import { compareDecimal } from '@/shared/utils/decimal'

import { LOSS_FUTURE } from '../constants'
import type { DeclareLossPayload, LossCause, Unit, UpdateLossPayload } from '../types'
import { localDateTime, toInstant } from './movement-form.schema'

export interface LossFormValues {
  itemId: string | null
  quantity: string | null
  unit: Unit | null
  cause: LossCause | null
  /** "DD/MM/AAAA" and "HH:MM", local (the masked fields). */
  date: string
  time: string
}

export type LossFormErrors = Partial<Record<'itemId' | 'quantity' | 'unit' | 'cause' | 'when', string>>

/** The base unit of a display unit: the units a loss of the item may be typed in (decision 22). */
export const BASE_OF: Record<Unit, 'g' | 'ml' | 'un'> = { kg: 'g', g: 'g', l: 'ml', ml: 'ml', un: 'un' }

export function lossFormDefaults(now: Date = new Date()): LossFormValues {
  const { date, time } = localDateTime(now)
  return { itemId: null, quantity: null, unit: null, cause: null, date, time }
}

/** Every error at once; the dialog shows them after the first try (as the Entrada). */
export function validateLossForm(values: LossFormValues, now: Date = new Date()): LossFormErrors {
  const errors: LossFormErrors = {}
  if (!values.itemId) errors.itemId = 'Escolha o insumo.'
  if (!values.unit) errors.unit = 'Escolha a unidade.'
  if (values.quantity === null || compareDecimal(values.quantity, '0') <= 0) errors.quantity = 'Informe a quantidade perdida.'
  else if ((values.unit === 'g' || values.unit === 'ml') && !/^\d+(\.0*)?$/.test(values.quantity)) {
    errors.quantity = 'Em g e ml, informe a quantidade sem casas decimais.'
  }
  if (!values.cause) errors.cause = 'Escolha a causa.'
  const when = toInstant(values.date, values.time)
  if (!when) errors.when = 'Informe a data e a hora da perda.'
  else if (when.getTime() > now.getTime()) errors.when = LOSS_FUTURE
  return errors
}

export function toUpdateLossPayload(values: LossFormValues): UpdateLossPayload {
  return {
    quantity: values.quantity ?? '0',
    unit: values.unit as Unit,
    cause: values.cause as LossCause,
    occurred_at: (toInstant(values.date, values.time) ?? new Date()).toISOString(),
  }
}

export function toDeclareLossPayload(values: LossFormValues): DeclareLossPayload {
  return { item_id: values.itemId ?? '', ...toUpdateLossPayload(values) }
}
