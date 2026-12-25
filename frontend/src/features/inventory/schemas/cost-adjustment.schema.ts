// The "Ajustar custo médio" form of the item detail (Inventory 61 §5)
import { z } from 'zod'

import { compareDecimal } from '@/shared/utils/decimal'

import { COST_ADJUSTMENT_REASON_MAX, COST_ADJUSTMENT_REASON_MIN } from '../constants'
import type { Unit } from '../types'
import { SUPPLIER_PRICE_MAX } from './item-supplier-form.schema'

const COST_MESSAGE = 'Informe um custo maior que zero.'
const REASON_MESSAGE = `Informe o motivo (de ${COST_ADJUSTMENT_REASON_MIN} a ${COST_ADJUSTMENT_REASON_MAX} caracteres).`

/** The cost is per the reference unit chosen in the dialog, the same ceiling as UnitPrice (Inventory 60 §5). */
export const costAdjustmentFormSchema = z.object({
  unitCost: z
    .string()
    .nullable()
    .refine((value) => value !== null && compareDecimal(value, '0') > 0, COST_MESSAGE)
    .refine((value) => value === null || compareDecimal(value, SUPPLIER_PRICE_MAX) <= 0, 'O custo pode ir até R$ 99.999,9999.'),
  reason: z
    .string()
    .transform((value) => value.trim())
    .pipe(z.string().min(COST_ADJUSTMENT_REASON_MIN, REASON_MESSAGE).max(COST_ADJUSTMENT_REASON_MAX, REASON_MESSAGE)),
})

export type CostAdjustmentFormValues = z.input<typeof costAdjustmentFormSchema>

export interface CostAdjustmentPayload {
  unit_cost: string
  /** What the cost is per: kg or g, L or ml, un. */
  unit: Unit
  reason: string
}

/** The body of POST /items/{id}/cost-adjustment, or the first message of each field. */
export function parseCostAdjustment(
  values: CostAdjustmentFormValues,
  unit: Unit,
): { payload: CostAdjustmentPayload } | { errors: { unitCost?: string; reason?: string } } {
  const parsed = costAdjustmentFormSchema.safeParse(values)
  if (parsed.success) return { payload: { unit_cost: parsed.data.unitCost as string, unit, reason: parsed.data.reason } }
  const errors: { unitCost?: string; reason?: string } = {}
  for (const issue of parsed.error.issues) {
    const field = issue.path[0] as 'unitCost' | 'reason'
    errors[field] ??= issue.message
  }
  return { errors }
}
