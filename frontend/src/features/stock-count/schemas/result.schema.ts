// The result of a submitted execution (Stock-Count 06 §5). The stockist gets another schema without
// any money field: the value fields are optional here (D3), never null for "absent".
import { z } from 'zod'

import { refSchema } from './common.schema'

const decimalTextSchema = z.string().regex(/^-?\d+(\.\d+)?$/)

/** What a result may carry: the two old causes stay readable in old counts. */
export const causeCodeSchema = z.enum(['breakage', 'waste', 'unlogged_consumption', 'unlogged_entry', 'count_error', 'unidentified'])

/** ResultItemOut (admin) or ResultItemReadOut (stockist): the value fields only for the admin. */
export const resultItemSchema = z.object({
  id: z.uuid(),
  position: z.number().int(),
  item: z.object({ id: z.uuid(), name: z.string(), sku: z.string().nullable(), category: z.string(), kind: z.string(), unit: z.string() }),
  groups: z.array(refSchema),
  /** Display unit, 3 places. */
  expected: decimalTextSchema,
  physical: decimalTextSchema,
  difference: decimalTextSchema,
  /** 2 places; null when nothing was expected. */
  percent: decimalTextSchema.nullable(),
  moved_during_count: z.boolean(),
  round_number: z.number().int(),
  recount_count: z.number().int(),
  cause: causeCodeSchema.nullable(),
  /** Display unit, signed: what the validation wrote (Stock-Count 16); null before it. */
  written_quantity: decimalTextSchema.nullable(),
  estimated_value: decimalTextSchema.nullable().optional(),
  cost_missing: z.boolean().optional(),
  written_value: decimalTextSchema.nullable().optional(),
  surplus_status: z.enum(['within_tolerance', 'accepted']).nullable().optional(),
})

/** ResultSummaryOut (admin) or ResultSummaryReadOut (stockist). */
export const resultSummarySchema = z.object({
  items_total: z.number().int(),
  items_counted: z.number().int(),
  items_excluded: z.number().int(),
  items_with_difference: z.number().int(),
  shortage_count: z.number().int(),
  surplus_count: z.number().int(),
  accuracy: decimalTextSchema.nullable(),
  moved_items: z.number().int(),
  /** "Sem leitura" (R14): expected and not read; once validated, what was written off. */
  labels_missing: z.number().int(),
  items_without_difference: z.number().int(),
  shortage_value: decimalTextSchema.optional(),
  surplus_value: decimalTextSchema.optional(),
  net_value: decimalTextSchema.optional(),
  items_without_cost: z.number().int().optional(),
})

/** LotListOut (Inventory 17): only what the read-only band shows. */
export const itemLotSchema = z.object({
  id: z.uuid(),
  code: z.string(),
  item: z.object({ unit: z.string() }),
  expires_at: z.iso.datetime({ offset: true }),
  balance: decimalTextSchema,
})
