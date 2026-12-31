// Responses of the review (Sales 05 §5), the confirmation (Sales 06 §5) and the posting read
// (Sales 08 §5), as Sales 20 left them (no balance, minimum nor shortfall): decimals as text, days as YYYY-MM-DD and instants with their offset.
import { z } from 'zod'

import { overlapSchema, postingNoticeSchema } from './import.schema'
import { coverageSchema } from './pairing.schema'
import { daySchema, decimalTextSchema } from './posting.schema'

const instantSchema = z.iso.datetime({ offset: true })
export const unitSchema = z.enum(['kg', 'g', 'l', 'ml', 'un'])
export const itemKindSchema = z.enum(['raw', 'semi_prepared'])
export const previewItemSchema = z.object({
  item_id: z.uuid(),
  name: z.string(),
  category: z.string(),
  unit: unitSchema,
  kind: itemKindSchema,
  /** The consumption the recipes expect, in the display unit (Sales 20: nothing leaves the stock). */
  requested: decimalTextSchema,
  /** At the average cost of the moment. */
  total_value: decimalTextSchema,
  unit_cost: decimalTextSchema.nullable(),
})

/** The products without value the review found (Sales 31). */
export const missingValueSchema = z.object({
  count: z.number().int(),
  accepted: z.number().int(),
  products: z.array(z.object({ code: z.string(), name: z.string(), quantity: decimalTextSchema, unread: z.boolean() })),
})

export const previewSchema = z.object({
  period: z.object({ start: daySchema, end: daySchema, days: z.number().int() }),
  overlaps: z.array(overlapSchema),
  /** All of them; `overlaps` shows up to ten (Sales 27). The defaults read an older API (Sales 29 D5). */
  overlaps_total: z.number().int().default(0),
  /** Days marked as without sales the confirmation will undo (Sales 26). */
  closed_days: z.array(daySchema).default([]),
  reversed_postings: z.array(postingNoticeSchema),
  coverage: coverageSchema,
  summary: z.object({
    products: z.number().int(),
    posted_products: z.number().int(),
    ignored_products: z.number().int(),
    items: z.number().int(),
    consumption_value: decimalTextSchema,
  }),
  warnings: z.array(z.object({ code: z.enum(['RECIPE_INACTIVE', 'ITEM_INACTIVE', 'ITEM_NOT_RESALE']), name: z.string() })),
  items: z.array(previewItemSchema),
  missing_value: missingValueSchema.default({ count: 0, accepted: 0, products: [] }),
  /** Not linked yet, out of the expected consumption (Sales 35); 0 for an API before it. */
  pending_products: z.number().int().default(0),
})

export const postingItemSchema = z.object({
  item_id: z.uuid(),
  name: z.string(),
  category: z.string(),
  kind: itemKindSchema,
  is_resale: z.boolean(),
  unit: unitSchema,
  /** Expected by the recipes of the confirmation day. */
  requested: decimalTextSchema,
  /** At the average cost of that moment. */
  total_value: decimalTextSchema,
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
})

export const postingDetailSchema = postingSchema.extend({
  reversal: z.object({ reversed_at: instantSchema, reversed_by_name: z.string(), reason: z.string() }).nullable(),
  /** Postings with days in common that nobody declared to be other sales (Sales 27). */
  pending_overlaps: z.array(overlapSchema).default([]),
  pending_overlaps_total: z.number().int().default(0),
  /** The revenue of part of the products, and who confirmed it (Sales 31). */
  missing_value_products: z.number().int().default(0),
  value_pending: z.boolean().default(false),
  value_confirmed_at: instantSchema.nullable().default(null),
  value_confirmed_by_name: z.string().nullable().default(null),
})
