import { z } from 'zod'

import { daySchema, instantSchema } from './common.schema'
import { routineListSchema } from './routine.schema'

/** RoutineOut (Stock-Count 03 §5): the detail and the answer of the writes. */
export const routineSchema = routineListSchema.extend({
  instructions: z.string().nullable(),
  starts_on: daySchema,
  modality_locked: z.boolean(),
  created_at: instantSchema,
  updated_at: instantSchema,
})

/** RoutinePreviewOut: the next three dates and the unique items of the chosen groups (or of all items). */
export const routinePreviewSchema = z.object({
  next_dates: z.array(daySchema),
  group_count: z.number().int(),
  unique_item_count: z.number().int(),
  shared_item_count: z.number().int(),
  /** Over 1,000 items today: an execution would not start (Stock-Count 25, COUNT_TOO_MANY_ITEMS). */
  too_large: z.boolean(),
})
