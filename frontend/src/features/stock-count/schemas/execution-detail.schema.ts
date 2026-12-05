import { z } from 'zod'

import { codeRefSchema, daySchema, instantSchema } from './common.schema'
import { executionListSchema } from './execution.schema'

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
  groups: z.array(
    z.object({ id: z.uuid(), name: z.string(), position: z.number().int(), total: z.number().int(), counted: z.number().int(), excluded: z.number().int() }),
  ),
  overlaps: z.array(z.object({ execution: codeRefSchema, item_count: z.number().int() })),
  // The period of the count (Stock-Count 31): the day it closes once submitted, the two days it may
  // close while in progress or awaiting validation, and the start when it covers every item
  closing_day: daySchema.nullable(),
  closing_day_choices: z.object({ previous: daySchema, same: daySchema }).nullable(),
  covers_all_items: z.boolean(),
  period_start: daySchema.nullable(),
})
