// What GET /dashboard/sales-menu answers (Dashboard 04 §5). Quantities and money stay text.
import { z } from 'zod'

import { cycleRefSchema } from './context.schema'

export const rankingRowSchema = z.object({
  rank: z.number().int(),
  kind: z.enum(['recipe', 'resale_item']),
  target_id: z.string().uuid(),
  name: z.string(),
  quantity: z.string(),
})

export const salesPerformanceSchema = z.object({
  state: z.enum(['ready', 'partial', 'no_sales', 'no_window']),
  coverage: z
    .object({
      covered_days: z.number().int(),
      days: z.number().int(),
      gaps: z.array(z.string()),
      missing_days: z.array(z.string()),
    })
    .nullable(),
  counted_postings: z.number().int(),
  left_out_postings: z.number().int(),
  total_groups: z.number().int(),
  top: z.array(rankingRowSchema),
  bottom: z.array(rankingRowSchema),
  dishes_without_sales: z.number().int().nullable(),
})

export const menuRowSchema = z.object({
  recipe_id: z.string().uuid(),
  code: z.string(),
  name: z.string(),
  category_name: z.string(),
  cost_per_portion: z.string(),
  menu_price: z.string(),
  profit: z.string(),
  cmv_percent: z.string(),
  health: z.enum(['profitable', 'balanced', 'alert']),
  missing_cost: z.boolean(),
})

export const menuCostsSchema = z.object({
  total_dishes: z.number().int(),
  missing_cost_count: z.number().int(),
  dishes: z.array(menuRowSchema),
})

export const salesMenuSchema = z.object({
  generated_at: z.string(),
  cycle: cycleRefSchema.nullable(),
  uses_sales: z.boolean(),
  category: z.string(),
  category_options: z.array(z.object({ id: z.string().uuid(), name: z.string() })),
  performance: salesPerformanceSchema.nullable(),
  menu_costs: menuCostsSchema,
})

export type RankingRow = z.infer<typeof rankingRowSchema>
export type SalesPerformance = z.infer<typeof salesPerformanceSchema>
export type MenuRow = z.infer<typeof menuRowSchema>
export type SalesMenu = z.infer<typeof salesMenuSchema>
