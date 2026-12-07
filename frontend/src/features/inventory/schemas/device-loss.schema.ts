// The loss of a raw item declared on the shared device (Operational 13 §8; Inventory 39): the form,
// its errors and the body of the write. The item comes from the row; the unit is the item's.
import { z } from 'zod'

import { compareDecimal } from '@/shared/utils/decimal'

import type { Unit } from '../types'
import { unitSchema } from './common.schema'

export const LOSS_CAUSES = ['spoiled', 'dropped', 'contamination', 'prep_error', 'other'] as const

export const deviceLossFormSchema = z
  .object({
    quantity: z.string().nullable(),
    unit: unitSchema,
    cause: z.enum(LOSS_CAUSES).nullable(),
    justification: z.string(),
  })
  .superRefine((value, ctx) => {
    if (!value.quantity || compareDecimal(value.quantity, '0') <= 0) {
      ctx.addIssue({ code: 'custom', path: ['quantity'], message: 'Informe a quantidade perdida.' })
    } else if ((value.unit === 'g' || value.unit === 'ml') && !/^\d+(\.0*)?$/.test(value.quantity)) {
      ctx.addIssue({ code: 'custom', path: ['quantity'], message: 'Em g e ml, informe a quantidade sem casas decimais.' })
    }
    if (!value.cause) ctx.addIssue({ code: 'custom', path: ['cause'], message: 'Escolha a causa.' })
    const size = value.justification.trim().length
    if (size < 10) ctx.addIssue({ code: 'custom', path: ['justification'], message: 'Escreva pelo menos 10 caracteres para justificar a perda.' })
    else if (size > 500) ctx.addIssue({ code: 'custom', path: ['justification'], message: 'A justificativa passa de 500 caracteres.' })
  })

/** The raw item the loss is declared for: the row that asks for it. */
export interface DeviceLossItem {
  id: string
  name: string
  unit: Unit
}

export type DeviceLossValues = z.input<typeof deviceLossFormSchema>
export type DeviceLossField = 'quantity' | 'cause' | 'justification'
export type DeviceLossErrors = Partial<Record<DeviceLossField, string>>

/** Every error at once; the dialog shows them after the first try. */
export function validateDeviceLoss(values: DeviceLossValues): DeviceLossErrors {
  const result = deviceLossFormSchema.safeParse(values)
  const errors: DeviceLossErrors = {}
  if (result.success) return errors
  for (const issue of result.error.issues) {
    const field = issue.path[0] as DeviceLossField
    errors[field] ??= issue.message
  }
  return errors
}

/** The body of the write, without who and the PIN (Inventory 39, §5). */
export function toDeviceLossBody(item: { id: string; unit: string }, values: DeviceLossValues) {
  return {
    item_id: item.id,
    quantity: values.quantity ?? '0',
    unit: item.unit,
    cause: values.cause ?? 'other',
    justification: values.justification.trim(),
  }
}
