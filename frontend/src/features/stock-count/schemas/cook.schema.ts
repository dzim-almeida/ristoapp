// What the API answers the cook (Stock-Count 50 §5; decisions 190 and 192): his cards only, progress counts
// and no value, responsible, routine nor result.
import { z } from 'zod'

import { instantSchema } from './common.schema'

/** CardOut as the cook sees it: progress counts only. */
export const cookCardSchema = z.object({
  id: z.uuid(),
  name: z.string(),
  position: z.number().int(),
  total: z.number().int(),
  counted: z.number().int(),
  excluded: z.number().int(),
  submitted_at: instantSchema.nullable(),
  submitted_by_name: z.string().nullable(),
})

/**
 * CookExecutionListOut: no responsible of the count, no routine, no accuracy and no card of other people.
 * The status is narrow on purpose: the server sends only these two to the cook (Stock-Count 50 D1).
 */
export const cookExecutionListSchema = z.object({
  id: z.uuid(),
  code: z.string(),
  name: z.string().nullable(),
  display_name: z.string(),
  status: z.enum(['in_progress', 'awaiting_validation']),
  started_at: instantSchema.nullable(),
  cards: z.array(cookCardSchema),
})

/** CookExecutionOut: the list entry and the instructions. */
export const cookExecutionSchema = cookExecutionListSchema.extend({ instructions: z.string().nullable() })
