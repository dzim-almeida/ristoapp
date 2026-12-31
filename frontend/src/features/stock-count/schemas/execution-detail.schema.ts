import { z } from 'zod'

import { codeRefSchema, daySchema, instantSchema, refSchema } from './common.schema'
import { executionListSchema } from './execution.schema'

/** A card: the item group frozen in the count (remodeling decision 189; Stock-Count 49 §5). */
export const cardSchema = z.object({
  id: z.uuid(),
  name: z.string(),
  position: z.number().int(),
  total: z.number().int(),
  counted: z.number().int(),
  excluded: z.number().int(),
  /** Null on cards frozen before Stock-Count 49 (decision 201). */
  responsible: refSchema.nullable(),
  submitted_at: instantSchema.nullable(),
  submitted_by_name: z.string().nullable(),
})

/** The last day of sales a closing includes (sales decisions 205 to 211): suggested by the measurements,
 * confirmed by the admin, within the limits the API accepts. */
export const salesDaySchema = z.object({
  suggested: daySchema.nullable(),
  confirmed: daySchema.nullable(),
  earliest: daySchema,
  latest: daySchema,
  /** The measurements lead to different suggestions. */
  spans_days: z.boolean(),
})

/** ExecutionOut (Stock-Count 04 §5): the progress screen and the answer of every action. */
export const executionSchema = executionListSchema.extend({
  timezone: z.string(),
  instructions: z.string().nullable(),
  created_by_name: z.string(),
  validated_by_name: z.string().nullable(),
  cancelled_by_name: z.string().nullable(),
  cancel_reason: z.string().nullable(),
  reversed_by_name: z.string().nullable(),
  reversal_reason: z.string().nullable(),
  last_saved_at: instantSchema.nullable(),
  groups: z.array(cardSchema),
  overlaps: z.array(z.object({ execution: codeRefSchema, item_count: z.number().int() })),
  /** Closings only, admin only, while the sales are read (227); absent on an older API. */
  sales_day: salesDaySchema.nullable().default(null),
})

export type SalesDay = z.infer<typeof salesDaySchema>
