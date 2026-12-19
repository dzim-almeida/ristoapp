// The suppliers of an item, as the Entrada needs them (Transactions 23 §7.1)
import { z } from 'zod'

import { unitSchema } from './movement.schema'

// Only what the drawer reads: the other fields are dropped, so a new origin of price in the backend
// cannot break the Entrada
export const entrySupplierSchema = z.object({
  price: z.string().nullable(), // R$ per display unit of the item, 4 places
  unit: unitSchema,
  supplier: z.object({ id: z.uuid(), name: z.string().min(1), is_active: z.boolean() }),
})
