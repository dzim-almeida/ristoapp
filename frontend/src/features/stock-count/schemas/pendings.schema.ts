// What stops the validation and what only warns (Stock-Count 16 §5, decision 113): GET /pendings.
import { z } from 'zod'

import { codeRefSchema, instantSchema, refSchema } from './common.schema'

const decimalTextSchema = z.string().regex(/^-?\d+(\.\d+)?$/)

const pendingLabelSchema = z.object({ portion_id: z.uuid(), lot_code: z.string(), label: z.string(), label_code: z.string() })

export const pendingSchema = z.object({
  kind: z.enum(['recount', 'surplus_above_tolerance', 'used_label_found', 'pot_irregular']),
  /** The count item. */
  item: refSchema,
  label: pendingLabelSchema.nullable(),
  /** Display unit: the surplus, or what the label is worth. */
  quantity: decimalTextSchema.nullable(),
  tolerance: decimalTextSchema.nullable(),
  reason: z.enum(['other_count', 'reversal', 'unexplained_line', 'unlotted_changed', 'no_marker']).nullable(),
  /** "used_label_found" only: how the label left the stock (Stock-Count 31, decision 155). */
  exit: z.enum(['reading', 'loss', 'discard', 'count']).nullable(),
  /** "used_label_found" only: the use to reverse, when the label was read or lost. */
  use_id: z.uuid().nullable(),
})

/** A label not found, still in stock: the validator classifies it (decision 154, Q4C). */
export const unreadLabelSchema = z.object({
  item: refSchema,
  label: pendingLabelSchema,
  portioning: z.enum(['portions', 'whole']),
  quantity: decimalTextSchema,
  lot_expired: z.boolean(),
  /** A hint only, never applied: a portion of an expired lot is suggested for discard. */
  suggested: z.enum(['discarded', 'left_without_reading']),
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
  /** Block the validation until each one is classified (Q4C). */
  unread_labels: z.array(unreadLabelSchema),
  warnings: z.array(warningSchema),
  completeness: z.enum(['complete', 'partial']),
  missing_items: z.number().int(),
  /** Closings only: excluded items, never blocking (decision 145). */
  missing_at_closing: z.array(refSchema),
  /** Late counts only: the closing it completes. */
  closing: codeRefSchema.nullable(),
})

/**
 * POST .../preview-pendings (Stock-Count 16, Revisão 12): the pendings with the discards chosen so far, written nowhere.
 * `unread_labels` leaves the discarded ones out, and they are listed here.
 */
export const pendingsPreviewSchema = pendingsSchema.extend({ discarded_labels: z.array(unreadLabelSchema) })
