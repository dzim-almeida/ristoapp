// GET /dashboard/dishes and /dashboard/dishes/chart
import { z } from 'zod'

import { decimalSchema } from './common.schema'

export const dishRowSchema = z.object({
  kind: z.enum(['dish', 'resale']),
  id: z.uuid(),
  name: z.string(),
  cost: decimalSchema.nullable(),
  cmv_percent: decimalSchema.nullable(),
  health: z.enum(['profitable', 'balanced', 'alert']).nullable(),
  sold: decimalSchema.nullable(),
  /** Part of the sales had no recorded cost: today's was used. */
  estimated: z.boolean(),
  /** Why there is no CMV %: "missing_cost", "no_price" or one this version does not know. */
  issue: z.string().nullable(),
})

export const dishChartSchema = z.object({
  /** "recipes": the cost and the price of today. */
  source: z.enum(['sales', 'recipes']),
  cycles: z.number().int(),
  cycles_with_sales: z.number().int(),
  dishes: z.array(dishRowSchema),
  dishes_total: z.number().int(),
  out_of_chart: z.number().int(),
})
