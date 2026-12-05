import { z } from 'zod'

import { instantSchema, refSchema } from './common.schema'

/**
 * EventOut (Stock-Count 06 §5): the trail of an execution, newest first. The type stays a text: a
 * new type of the backend shows as "Evento registrado" (D5), never as an error.
 */
export const eventSchema = z.object({
  id: z.uuid(),
  event_type: z.string(),
  item: refSchema.nullable(),
  actor_name: z.string(),
  reason: z.string().nullable(),
  details: z.record(z.string(), z.unknown()).nullable(),
  created_at: instantSchema,
})
