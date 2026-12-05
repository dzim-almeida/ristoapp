// The report of a validated count and its week CMV (Stock-Count 21 §8; backend Stock-Count 18 and 28).
// Quantities in the display unit and values in R$ come as text; admin only.
import { z } from 'zod'

import { codeRefSchema, daySchema, instantSchema, refSchema } from './common.schema'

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

export const weekCmvSchema = z.object({
  previous: codeRefSchema,
  start: instantSchema,
  end: instantSchema,
  /** Both ends are complete counts. */
  closed: z.boolean(),
  raw_counted: decimalTextSchema,
  semi_produced: decimalTextSchema,
  semi_out: decimalTextSchema,
  discards: decimalTextSchema,
  surpluses: decimalTextSchema,
  others: decimalTextSchema,
  total: decimalTextSchema,
  /** The sales of the window, only when whole postings cover every day (Stock-Count 28). */
  revenue: decimalTextSchema.nullable(),
  /** total / revenue × 100; only with revenue and a closed week. */
  cmv_percent: decimalTextSchema.nullable(),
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
  /** The day this count closes and, for a complete count after another, the day after it (Stock-Count 31). */
  closing_day: daySchema,
  period_start: daySchema.nullable(),
  completeness: z.enum(['complete', 'partial']),
  missing_items: z.number().int(),
  /** Null: no valid count before this one. */
  week: weekCmvSchema.nullable(),
  items: z.array(reportItemSchema),
  returns_not_found: z.array(returnNotFoundSchema),
})

export type ReportBand = z.infer<typeof reportBandSchema>
export type ReportItem = z.infer<typeof reportItemSchema>
export type WeekCmv = z.infer<typeof weekCmvSchema>
export type ReturnNotFound = z.infer<typeof returnNotFoundSchema>
export type CountReport = z.infer<typeof countReportSchema>
