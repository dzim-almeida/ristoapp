import { z } from 'zod'

import { instantSchema } from './common.schema'
import { measurementSchema } from './item.schema'

/** RoundOut (Stock-Count 06 §5): one round of an item, the newest first. */
export const roundSchema = z.object({
  number: z.number().int(),
  kind: z.enum(['initial', 'recount']),
  status: z.enum(['open', 'submitted', 'superseded']),
  /** Display unit, 3 places. */
  reference_balance: z.string().regex(/^-?\d+(\.\d+)?$/),
  reference_taken_at: instantSchema,
  moved_during_count: z.boolean(),
  requested_by_name: z.string().nullable(),
  request_reason: z.string().nullable(),
  started_at: instantSchema,
  submitted_at: instantSchema.nullable(),
  measurements: z.array(measurementSchema),
})
