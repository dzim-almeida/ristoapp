// What GET /dashboard/stock answers (Dashboard 03 §5): today's position, no cycle. Money stays text.
import { z } from 'zod'

export const categorySliceSchema = z.object({
  category_id: z.string().uuid(),
  name: z.string(),
  value: z.string(),
  share_percent: z.string().nullable(),
  items_with_balance: z.number().int(),
  items_without_cost: z.number().int(),
})

export const stockSchema = z.object({
  generated_at: z.string(),
  value: z.object({
    as_of: z.string(),
    total_value: z.string(),
    items_with_balance: z.number().int(),
    items_without_cost: z.number().int(),
    last_complete_count: z
      .object({ execution_id: z.string().uuid(), code: z.string(), cut_at: z.string(), day: z.string() })
      .nullable(),
    categories: z.array(categorySliceSchema),
  }),
  below_minimum: z.object({
    total: z.number().int(),
    out_of_stock: z.number().int(),
    below_minimum_with_balance: z.number().int(),
  }),
  expiry: z.object({
    as_of: z.string(),
    expired: z.number().int(),
    within_24h: z.number().int(),
    in_2_to_3_days: z.number().int(),
    expiring_total: z.number().int(),
  }),
})

export type CategorySlice = z.infer<typeof categorySliceSchema>
export type Stock = z.infer<typeof stockSchema>
