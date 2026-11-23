// Responses of the sales API (Sales 08 §5 and Sales 09 §5). Own schemas: features do not import
// each other.
import { z } from 'zod'

/** Fixed-point decimal text, as the API sends a Decimal ("92.0", "18432.50"). */
export const decimalTextSchema = z.string().regex(/^-?\d+(\.\d+)?$/)
/** A calendar day, "YYYY-MM-DD". */
export const daySchema = z.string().regex(/^\d{4}-\d{2}-\d{2}$/)

export const rhythmSchema = z.enum(['daily', 'weekly', 'monthly'])

/** PostingListOut: a line of the history. */
export const postingListSchema = z.object({
  id: z.uuid(),
  code: z.string().min(1),
  status: z.enum(['confirmed', 'reversed']),
  source: z.enum(['file', 'manual']),
  /** From the file name; null in a manual entry. */
  file_format: z.enum(['csv', 'xlsx']).nullable(),
  products_count: z.number().int().nonnegative(),
  period_start: daySchema,
  period_end: daySchema,
  confirmed_at: z.iso.datetime({ offset: true }),
  created_by_name: z.string(),
  /** Coverage of the revenue and of the units; null without revenue. */
  revenue_percent: decimalTextSchema.nullable(),
  units_percent: decimalTextSchema.nullable(),
  items_count: z.number().int().nonnegative(),
  /** Items with a pending shortfall now. */
  items_with_shortfall: z.number().int().nonnegative(),
  reversed_at: z.iso.datetime({ offset: true }).nullable(),
  reversed_by_name: z.string().nullable(),
})

/** PostingsSummaryOut: the four cards. */
export const postingsSummarySchema = z.object({
  month_postings: z.number().int().nonnegative(),
  last_period_start: daySchema.nullable(),
  last_period_end: daySchema.nullable(),
  consumption_value: decimalTextSchema,
  last_revenue_percent: decimalTextSchema.nullable(),
  open_shortfall_items: z.number().int().nonnegative(),
  open_shortfall_postings: z.number().int().nonnegative(),
})

/** SalesStatusOut (Sales 09): how far the sales are posted. */
export const salesStatusSchema = z.object({
  posted_until: daySchema.nullable(),
  last_confirmed_at: z.iso.datetime({ offset: true }).nullable(),
  rhythm: rhythmSchema,
  today: daySchema,
  days_behind: z.number().int().nonnegative().nullable(),
  overdue: z.boolean(),
})

export const settingsSchema = z.object({ rhythm: rhythmSchema })
