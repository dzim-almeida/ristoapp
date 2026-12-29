// "Minhas movimentações" of the cook (Inventory 33 §5; Inventory 34 §8): what the person did in the
// last 7 days, with the quantity of the action itself; no balance nor cost (count decision 122).
import { z } from 'zod'

import { lossCauseSchema } from './declared-loss.schema'
import { decimalTextSchema, unitSchema } from './movement.schema'

export const myMovementKindSchema = z.enum(['label_use', 'label_return', 'label_leftover', 'production', 'declared_loss', 'discard'])

export const myMovementSchema = z.object({
  id: z.uuid(),
  kind: myMovementKindSchema,
  occurred_at: z.iso.datetime({ offset: true }),
  actor_name: z.string().min(1),
  item: z.object({ id: z.uuid(), name: z.string().min(1), unit: unitSchema }),
  /** Display unit, positive: what the action took, gave back, made or lost. */
  quantity: decimalTextSchema,
  lot_code: z.string().nullable(),
  /** "Porção 3 de 10". */
  label: z.string().nullable(),
  /** The production order (the lot of a completed order has the same code). */
  reference_code: z.string().nullable(),
  use_id: z.uuid().nullable(),
  loss_id: z.uuid().nullable(),
  cause: lossCauseSchema.nullable(),
  /** A declared loss, for who asks (count decision 106). */
  can_edit: z.boolean().nullable(),
})
