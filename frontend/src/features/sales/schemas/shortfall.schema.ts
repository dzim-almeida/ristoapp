// Responses of the shortfalls (Sales 07 §5, revision 1): decimals as text in the item's unit.
import { z } from 'zod'

import { daySchema, decimalTextSchema } from './posting.schema'
import { unitSchema } from './review.schema'

const instantSchema = z.iso.datetime({ offset: true })
const postingReasonSchema = z.enum(['NO_STOCK', 'ONLY_EXPIRED'])

export const shortfallSchema = z.object({
  item_id: z.uuid(),
  name: z.string(),
  unit: unitSchema,
  pending: decimalTextSchema,
  reason: z.enum(['NO_STOCK', 'ONLY_EXPIRED', 'MIXED']),
  balance: decimalTextSchema,
  coverable: decimalTextSchema,
  coverable_value: decimalTextSchema,
  average_cost: decimalTextSchema.nullable(),
  postings: z.array(
    z.object({
      posting_id: z.uuid(),
      code: z.string(),
      period_start: daySchema,
      period_end: daySchema,
      confirmed_at: instantSchema,
      pending: decimalTextSchema,
      reason: postingReasonSchema,
    }),
  ),
})

export const shortfallsSummarySchema = z.object({
  items: z.number().int(),
  postings: z.number().int(),
  posting_codes: z.array(z.string()),
  oldest_posting_code: z.string().nullable(),
  oldest_confirmed_at: instantSchema.nullable(),
  resolvable_items: z.number().int(),
})

export const resolutionSchema = z.object({
  item_id: z.uuid(),
  name: z.string(),
  unit: unitSchema,
  resolved: decimalTextSchema,
  total_value: decimalTextSchema,
  still_pending: decimalTextSchema,
  postings: z.array(z.object({ posting_id: z.uuid(), code: z.string(), resolved: decimalTextSchema, still_pending: decimalTextSchema })),
})
