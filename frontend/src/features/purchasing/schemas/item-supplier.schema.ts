// Reads GET /inventory/items/{item_id}/suppliers (Inventory 53 §5): a schema of this feature for another
// module's API (Purchasing 06 §7.2; features do not import each other)
import { z } from 'zod'

import { decimalText, isoDateTime, unitSchema } from './purchase.schema'

export const itemSupplierSchema = z.object({
  supplier: z.object({ id: z.uuid(), name: z.string().min(1), is_active: z.boolean() }),
  primary_vendor_name: z.string().nullable(),
  unit: unitSchema, // the unit of `price`
  price: decimalText.nullable(),
  price_updated_at: isoDateTime.nullable(),
  price_source: z.enum(['manual', 'entry', 'reversal', 'base_unit_change']).nullable(),
  linked_at: isoDateTime,
})
