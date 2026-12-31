// Responses of the days without sales (Sales 26 §4).
import { z } from 'zod'

import { daySchema } from './posting.schema'

export const closedDaySchema = z.object({
  day: daySchema,
  created_at: z.iso.datetime({ offset: true }),
  created_by_name: z.string(),
})

export const closedDaysSchema = z.array(closedDaySchema)
