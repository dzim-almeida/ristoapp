import { z } from 'zod'

import { codeRefSchema, instantSchema } from './common.schema'
import { executionListSchema } from './execution.schema'

/** PreviewOut (Stock-Count 04 §5): the deduplicated summary of an ad hoc selection. */
export const selectionPreviewSchema = z.object({
  item_count: z.number().int(),
  skipped_inactive: z.number().int(),
  groups: z.array(z.object({ id: z.uuid(), name: z.string(), item_count: z.number().int() })),
  too_large: z.boolean(),
})

/** ExecutionOut: the answer of creating and starting an execution. */
export const executionSchema = executionListSchema.extend({
  timezone: z.string(),
  instructions: z.string().nullable(),
  created_by_name: z.string(),
  validated_by_name: z.string().nullable(),
  cancelled_by_name: z.string().nullable(),
  cancel_reason: z.string().nullable(),
  last_saved_at: instantSchema.nullable(),
  groups: z.array(
    z.object({ id: z.uuid(), name: z.string(), position: z.number().int(), total: z.number().int(), counted: z.number().int(), excluded: z.number().int() }),
  ),
  overlaps: z.array(z.object({ execution: codeRefSchema, item_count: z.number().int() })),
})
