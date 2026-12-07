// What GET /dashboard/production-count answers (Dashboard 05 §5). The key "yield" is a word of JavaScript
// in the API too, so the schema reads it under its own name; money stays text.
import { z } from 'zod'

import { cycleRefSchema } from './context.schema'

export const productionCountSchema = z.object({
  generated_at: z.string(),
  yield: z.object({
    state: z.enum(['ready', 'no_orders', 'no_cycle']),
    cycle: cycleRefSchema.nullable(),
    total: z.number().int(),
    below_planned: z.number().int(),
    low: z.number().int(),
    slightly_below: z.number().int(),
    on_target: z.number().int(),
  }),
  reliability: z.object({
    state: z.enum(['ready', 'no_closing']),
    closing: z
      .object({ execution_id: z.string().uuid(), code: z.string(), cut_at: z.string(), day: z.string() })
      .nullable(),
    surplus_value: z.string().nullable(),
    counted_items: z.number().int(),
    cost_missing_items: z.number().int(),
  }),
})

export type ProductionCount = z.infer<typeof productionCountSchema>
