import { z } from 'zod'

import { instantSchema, refSchema } from './common.schema'

/**
 * The details of a pot_accepted event (Stock-Count 31, decision 153). `label_pending` (Stock-Count 32 Revisão 14) is
 * read from the label of the lot each time the trail is read: the print comes after the event.
 */
export const potAcceptedDetailsSchema = z.object({
  lot_code: z.string(),
  reissue_label: z.boolean().optional(),
  label_pending: z.boolean().optional(),
})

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
