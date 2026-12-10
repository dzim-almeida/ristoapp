// Responses of the review (Sales 05 §5), the confirmation (Sales 06 §5) and the posting read
// (Sales 08 §5): decimals as text, days as YYYY-MM-DD and instants with their offset.
import { z } from 'zod'

import { overlapSchema, postingNoticeSchema } from './import.schema'
import { coverageSchema } from './pairing.schema'
import { daySchema, decimalTextSchema } from './posting.schema'

const instantSchema = z.iso.datetime({ offset: true })
export const unitSchema = z.enum(['kg', 'g', 'l', 'ml', 'un'])
export const itemKindSchema = z.enum(['raw', 'semi_prepared'])
export const stockLevelSchema = z.enum(['out_of_stock', 'critical', 'low', 'ideal', 'excess', 'pending_limits'])
export const shortfallReasonSchema = z.enum(['NO_STOCK', 'ONLY_EXPIRED']).nullable()

export const previewLotSchema = z.object({
  lot_id: z.uuid().nullable(),
  code: z.string().nullable(),
  expires_at: instantSchema.nullable(),
  quantity: decimalTextSchema,
})

export const previewItemSchema = z.object({
  item_id: z.uuid(),
  name: z.string(),
  category: z.string(),
  unit: unitSchema,
  kind: itemKindSchema,
  min_stock: decimalTextSchema.nullable(),
  requested: decimalTextSchema,
  posted: decimalTextSchema,
  shortfall: decimalTextSchema,
  reason: shortfallReasonSchema,
  total_value: decimalTextSchema,
  unit_cost: decimalTextSchema.nullable(),
  balance_after: decimalTextSchema,
  level_after: stockLevelSchema,
  below_minimum_after: z.boolean(),
  lots: z.array(previewLotSchema),
})

export const previewSchema = z.object({
  period: z.object({ start: daySchema, end: daySchema, days: z.number().int() }),
  overlaps: z.array(overlapSchema),
  reversed_postings: z.array(postingNoticeSchema),
  coverage: coverageSchema,
  summary: z.object({
    products: z.number().int(),
    posted_products: z.number().int(),
    ignored_products: z.number().int(),
    items: z.number().int(),
    consumption_value: decimalTextSchema,
    items_with_shortfall: z.number().int(),
    items_below_minimum: z.number().int(),
  }),
  warnings: z.array(z.object({ code: z.enum(['RECIPE_INACTIVE', 'ITEM_INACTIVE', 'ITEM_NOT_RESALE']), name: z.string() })),
  items: z.array(previewItemSchema),
})

export const postingItemSchema = z.object({
  item_id: z.uuid(),
  name: z.string(),
  category: z.string(),
  kind: itemKindSchema,
  is_resale: z.boolean(),
  unit: unitSchema,
  requested: decimalTextSchema,
  posted: decimalTextSchema,
  shortfall: decimalTextSchema,
  resolved: decimalTextSchema,
  min_stock: decimalTextSchema.nullable(),
  balance_after: decimalTextSchema,
  reason: shortfallReasonSchema,
  total_value: decimalTextSchema,
  balance_now: decimalTextSchema,
  level_now: stockLevelSchema,
  below_minimum: z.boolean(),
})

export const postingProductSchema = z.object({
  position: z.number().int(),
  code: z.string().nullable(),
  name: z.string(),
  quantity: decimalTextSchema,
  unit_price: decimalTextSchema.nullable(),
  revenue: decimalTextSchema.nullable(),
  target_kind: z.enum(['recipe', 'resale_item', 'ignore']),
  recipe_code: z.string().nullable(),
  recipe_name: z.string().nullable(),
  item_id: z.uuid().nullable(),
})

/** PostingOut (201 of the confirmation). */
export const postingSchema = z.object({
  id: z.uuid(),
  code: z.string(),
  status: z.enum(['confirmed', 'reversed']),
  source: z.enum(['file', 'manual']),
  period_start: daySchema,
  period_end: daySchema,
  file: z.object({ name: z.string(), size: z.number().int(), sha256: z.string(), uploaded_at: instantSchema }).nullable(),
  confirmed_at: instantSchema,
  created_by_name: z.string(),
  coverage: coverageSchema,
  consumption_value: decimalTextSchema,
  items: z.array(postingItemSchema),
  products: z.array(postingProductSchema),
  below_minimum: z.array(z.uuid()),
  shortfalls_pending: z.number().int(),
})

export const postingDetailSchema = postingSchema.extend({
  reversal: z.object({ reversed_at: instantSchema, reversed_by_name: z.string(), reason: z.string() }).nullable(),
  resolutions: z.array(
    z.object({
      item_id: z.uuid(),
      name: z.string(),
      quantity: decimalTextSchema,
      total_value: decimalTextSchema,
      resolved_by_name: z.string(),
      created_at: instantSchema,
    }),
  ),
})
