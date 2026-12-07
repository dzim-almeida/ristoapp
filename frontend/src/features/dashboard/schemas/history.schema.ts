// What GET /dashboard/count-history answers (Dashboard 13 §5): oldest first, at most 8 cycles.
import { z } from 'zod'

import { cycleRefSchema } from './context.schema'
import { noComparisonSchema, revisionSchema, variationSchema } from './financial.schema'

export const historyCycleSchema = z.object({
  cycle: cycleRefSchema,
  value: z.string(),
  is_last_cycle: z.boolean(),
  variation: variationSchema.nullable(),
  no_comparison: noComparisonSchema.nullable(),
  revision: revisionSchema.nullable(),
})

export const countHistorySchema = z.object({
  generated_at: z.string(),
  cycles: z.array(historyCycleSchema),
})

export type HistoryCycle = z.infer<typeof historyCycleSchema>
export type CountHistory = z.infer<typeof countHistorySchema>
