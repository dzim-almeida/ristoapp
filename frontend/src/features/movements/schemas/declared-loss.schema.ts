// Responses of the declared losses tab (Stock-Count 27) and of the declared losses routes
// (Inventory 29). Own schemas: this feature never imports another one.
import { z } from 'zod'

import { decimalTextSchema, unitSchema } from './movement.schema'

/** Estragou · Queda ou quebra · Contaminação · Erro de preparo · Outro (count decision 105). */
export const lossCauseSchema = z.enum(['spoiled', 'dropped', 'contamination', 'prep_error', 'other'])

/** Where the loss stands in the count (Stock-Count 27 §5). */
export const lossSituationSchema = z.enum(['open', 'counted', 'exceeds', 'cancelled'])

const codeRefSchema = z.object({ id: z.uuid(), code: z.string() })

/** A row of GET /stock-count/declared-losses; `estimated_value` only for the admin (decision 138). */
export const declaredLossSchema = z.object({
  id: z.uuid(),
  item: z.object({ id: z.uuid(), name: z.string(), unit: unitSchema, category_name: z.string() }),
  quantity: decimalTextSchema,
  unit: unitSchema,
  cause: lossCauseSchema,
  occurred_at: z.iso.datetime({ offset: true }),
  notes: z.string().nullable(),
  actor_id: z.uuid(),
  actor_name: z.string(),
  from_device: z.boolean(),
  reference: codeRefSchema.nullable(),
  created_at: z.iso.datetime({ offset: true }),
  can_edit: z.boolean(),
  situation: lossSituationSchema,
  count: codeRefSchema.nullable(),
  cancelled_at: z.iso.datetime({ offset: true }).nullable(),
  cancelled_by_name: z.string().nullable(),
  estimated_value: decimalTextSchema.nullable().optional(),
})

/** GET /stock-count/declared-losses/summary; `open_value` only for the admin. */
export const lossesSummarySchema = z.object({
  since: z.iso.datetime({ offset: true }).nullable(),
  open_count: z.number().int(),
  open_items: z.number().int(),
  top_cause: lossCauseSchema.nullable(),
  month: z.string(),
  exceeding_count: z.number().int(),
  last_count: codeRefSchema.nullable(),
  actors: z.array(z.object({ id: z.uuid(), name: z.string() })),
  open_value: decimalTextSchema.optional(),
})

/** What POST and PATCH /inventory/declared-losses answer: only what the screen says back. */
export const savedLossSchema = z.object({
  id: z.uuid(),
  item: z.object({ id: z.uuid(), name: z.string(), unit: unitSchema }),
  quantity: decimalTextSchema,
  unit: unitSchema,
})

/** A line of GET /inventory/items?kind=raw for the loss dialog: what every role gets, the cook
 * included (Inventory 33: no stock for the cook). */
export const lossItemOptionSchema = z.object({
  id: z.uuid(),
  name: z.string(),
  unit: unitSchema,
  category: z.object({ name: z.string() }).nullable(), // optional since Inventory 47
})
