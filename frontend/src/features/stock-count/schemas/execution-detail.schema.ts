import { z } from 'zod'

import { codeRefSchema, instantSchema, refSchema } from './common.schema'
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
})
