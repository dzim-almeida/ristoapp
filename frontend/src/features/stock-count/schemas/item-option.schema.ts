// The item search and the item groups of the new count read GET /inventory/items with a schema of its own, as
// the movements feature does (no import from the inventory feature, rule 3).
import { z } from 'zod'

/** A row of GET /inventory/items: only what the dialog shows. */
export const itemOptionSchema = z.object({
  id: z.uuid(),
  name: z.string(),
  sku: z.string().nullable(),
  category: z.object({ id: z.uuid(), name: z.string() }).nullable(), // optional since Inventory 47
  unit: z.enum(['kg', 'g', 'l', 'ml', 'un']),
  kind: z.enum(['raw', 'semi_prepared']),
  is_resale: z.boolean(),
  is_active: z.boolean(),
})

/** GroupOptionOut of the inventory (Inventory 48): the item groups for the partial count (decision 186). */
export const itemGroupOptionSchema = z.object({ id: z.uuid(), name: z.string(), is_system: z.boolean() })
