// The state of the sales postings (Sales 09 §5), read for the late sales notice. Its own schema:
// a feature never imports another one (rule 3), as the inventory does.
import { z } from 'zod'

import { daySchema, instantSchema } from './common.schema'

export const salesStatusSchema = z.object({
  posted_until: daySchema.nullable(),
  last_confirmed_at: instantSchema.nullable(),
  rhythm: z.enum(['daily', 'weekly', 'monthly']),
  today: daySchema,
  days_behind: z.number().int().min(0).nullable(),
  overdue: z.boolean(),
})
