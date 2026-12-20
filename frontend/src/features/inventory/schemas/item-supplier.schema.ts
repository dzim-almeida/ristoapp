// Responses of the supplier routes read by the item detail (Inventory 56 §7.1)
import { z } from 'zod'

import { unitSchema } from './common.schema'

export const itemSupplierSchema = z.object({
  price: z.string().nullable(), // R$ per display unit, 4 places
  price_updated_at: z.iso.datetime({ offset: true }).nullable(),
  // Read as text on purpose (D6): a new origin in the backend must not break the whole list
  price_source: z.string().nullable(),
  supplier: z.object({ id: z.uuid(), name: z.string().min(1), is_active: z.boolean() }),
  primary_vendor_name: z.string().nullable(),
  unit: unitSchema,
  linked_at: z.iso.datetime({ offset: true }),
})

// A row of GET /suppliers, only what the search needs
export const supplierOptionSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  is_active: z.boolean(),
  primary_vendor: z.object({ name: z.string() }).nullable(),
})
