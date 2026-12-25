import { z } from 'zod'

import { daySchema, instantSchema } from './common.schema'

/** OverviewOut (Stock-Count 53 §5): three cards and the cycle notice, no routine. */
export const overviewSchema = z.object({
  today: daySchema,
  in_progress: z.number().int(),
  awaiting_validation: z.number().int(),
  completed_this_month: z.number().int(),
  /** The cut of the last complete count, not reversed (Stock-Count 32 §10.1): the cycle notice. */
  last_complete_count_at: instantSchema.nullable(),
})

/** ResponsibleOut (Stock-Count 53 §5): the cook is a card responsible only (remodeling decision 189). */
export const responsibleSchema = z.object({
  id: z.uuid(),
  name: z.string(),
  role: z.enum(['admin', 'stockist', 'cook']),
})
