// The report of a validated count and the cycle it closes (Stock-Count 21 §8 and 32 §10.7; backend Stock-Count 18 and 30).
// Quantities in the display unit and values in R$ come as text; admin only.
import { z } from 'zod'

import { cycleSchema } from './cmv.schema'
import { codeRefSchema, instantSchema, refSchema } from './common.schema'

const decimalTextSchema = z.string().regex(/^-?\d+(\.\d+)?$/)

/** Unexplained over what left: up to 5%, up to 15%, above (write-off decision 73). */
export const reportBandSchema = z.enum(['green', 'amber', 'red'])

export const reportItemSchema = z.object({
  item: refSchema,
  stock_item_id: z.uuid(),
  kind: z.string(),
  unit: z.string(),
  use: z.enum(['direct', 'sub_recipe_only']).nullable(),
  /** The previous measurement of the item; null = since ever (the first one). */
  window_start: instantSchema.nullable(),
  window_end: instantSchema,
  real: decimalTextSchema,
  real_value: decimalTextSchema,
  estimated: decimalTextSchema,
  estimated_value: decimalTextSchema,
  /** The sales; null without comparison. */
  expected: decimalTextSchema.nullable(),
  expected_value: decimalTextSchema.nullable(),
  /** Why the sales are not compared: a code the screen does not know reads as the generic text. */
  sales_gaps: z.array(z.string()),
  losses: decimalTextSchema,
  losses_value: decimalTextSchema,
  unexplained: decimalTextSchema.nullable(),
  unexplained_value: decimalTextSchema.nullable(),
  unexplained_percent: decimalTextSchema.nullable(),
  band: reportBandSchema.nullable(),
  /** False: direct use without sales to compare (count decision 118). */
  judged: z.boolean(),
  semi: z
    .object({ read: decimalTextSchema, without_reading: decimalTextSchema, discarded: decimalTextSchema, surplus: decimalTextSchema })
    .nullable(),
  cost_missing: z.boolean(),
})

export const returnNotFoundSchema = z.object({
  returned_by_name: z.string(),
  item: refSchema,
  labels: z.number().int(),
  quantity: decimalTextSchema,
})

export const countReportSchema = z.object({
  execution: codeRefSchema,
  cut_at: instantSchema,
  completeness: z.enum(['complete', 'partial']),
  missing_items: z.number().int(),
  /** The closed cycle this count ends; null otherwise (Stock-Count 30). */
  cycle: cycleSchema.nullable(),
  cycle_status: z.enum(['closed', 'incomplete', 'first_closing', 'not_a_closing']),
  items: z.array(reportItemSchema),
  returns_not_found: z.array(returnNotFoundSchema),
})

export type ReportBand = z.infer<typeof reportBandSchema>
export type ReportItem = z.infer<typeof reportItemSchema>
export type CycleStatus = CountReport['cycle_status']
export type ReturnNotFound = z.infer<typeof returnNotFoundSchema>
export type CountReport = z.infer<typeof countReportSchema>
