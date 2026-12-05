// What stops the validation and what only warns (Stock-Count 16 §5, decision 113): GET /pendings.
import { z } from 'zod'

import { instantSchema, refSchema } from './common.schema'

const decimalTextSchema = z.string().regex(/^-?\d+(\.\d+)?$/)

export const pendingSchema = z.object({
  kind: z.enum(['recount', 'surplus_above_tolerance', 'used_label_found']),
  /** The count item. */
  item: refSchema,
  label: z.object({ portion_id: z.uuid(), lot_code: z.string(), label: z.string(), label_code: z.string() }).nullable(),
  /** Display unit: the surplus, or what the label is worth. */
  quantity: decimalTextSchema.nullable(),
  tolerance: decimalTextSchema.nullable(),
  reason: z.enum(['other_count', 'reversal', 'unexplained_line', 'unlotted_changed', 'no_marker']).nullable(),
})

export const warningSchema = z.object({
  kind: z.enum(['order_open_at_cut', 'order_completed_while_measuring', 'recounted_after_cut', 'consumption_below_estimate', 'purchase_after_marker']),
  item: refSchema.nullable(),
  order: z.object({ id: z.uuid(), code: z.string(), recipe_name: z.string() }).nullable(),
  /** Display unit: the consumption, or the quantity of the purchase. */
  real: decimalTextSchema.nullable(),
  estimated: decimalTextSchema.nullable(),
  received_at: instantSchema.nullable(),
})

export const pendingsSchema = z.object({
  cut_at: instantSchema,
  required: z.array(pendingSchema),
  warnings: z.array(warningSchema),
  completeness: z.enum(['complete', 'partial']),
  missing_items: z.number().int(),
})
