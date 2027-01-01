// What the answers of the dashboard share (backend `schemas/common.py`). Money, quantities and percents are decimal text.
import { z } from 'zod'

export const decimalSchema = z.string().regex(/^-?\d+(\.\d+)?$/)
export const daySchema = z.string().regex(/^\d{4}-\d{2}-\d{2}$/)
export const monthSchema = z.string().regex(/^\d{4}-(0[1-9]|1[0-2])$/)

export const refSchema = z.object({ id: z.uuid(), name: z.string() })

/** A complete count: where the screen leads to. */
export const countRefSchema = z.object({ id: z.uuid(), code: z.string(), day: daySchema })

export const incompleteCountSchema = countRefSchema.extend({ missing_items: z.number().int() })

export const groupRefSchema = z.object({
  id: z.uuid(),
  name: z.string(),
  kind: z.enum(['regular', 'preparations', 'removed']),
  /** 1 to 10; null in "preparations" (fixed color) and "removed". */
  color_position: z.number().int().nullable(),
})

/** opening + purchases + initial balance + cost adjustments + outside change − closing = cmv. */
export const flowSchema = z.object({
  opening_value: decimalSchema,
  purchases_value: decimalSchema,
  initial_balance_value: decimalSchema,
  cost_adjustments_value: decimalSchema,
  outside_change_value: decimalSchema,
  /** "preparations" only, as `left_value`. */
  produced_value: decimalSchema.nullable(),
  left_value: decimalSchema.nullable(),
  closing_value: decimalSchema,
  cmv: decimalSchema,
  cmv_percent: decimalSchema.nullable(),
})
