// What GET /dashboard/purchases-pending answers (Dashboard 06 §5). Money stays text.
import { z } from 'zod'

import { cycleRefSchema } from './context.schema'

export const purchaseRowSchema = z.object({
  rank: z.number().int(),
  stock_item_id: z.string().uuid(),
  name: z.string(),
  unit: z.string(),
  value: z.string(),
  share_percent: z.string().nullable(),
})

export const purchasesPendingSchema = z.object({
  generated_at: z.string(),
  purchases: z.object({
    state: z.enum(['ready', 'no_purchases', 'no_cycle']),
    cycle: cycleRefSchema.nullable(),
    is_last_cycle: z.boolean(),
    total_value: z.string(),
    items_with_purchases: z.number().int(),
    top: z.array(purchaseRowSchema),
  }),
  pendings: z.object({
    as_of: z.string(),
    items_out_of_stock: z.number().int(),
    lots_expired: z.number().int(),
    counts_awaiting_validation: z.number().int(),
    counts_overdue: z.number().int(),
    items_without_cost: z.number().int(),
    incomplete_closing: z
      .object({ execution_id: z.string().uuid(), code: z.string(), missing_items: z.number().int() })
      .nullable(),
    total: z.number().int(),
  }),
})

export type PurchaseRow = z.infer<typeof purchaseRowSchema>
export type PurchasesPending = z.infer<typeof purchasesPendingSchema>
