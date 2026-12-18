// Responses of the supplier item routes, mirroring Inventory 53 §5 (Purchasing 04 §7.1)
import { z } from 'zod'

export const unitSchema = z.enum(['kg', 'g', 'l', 'ml', 'un']) // display unit, mirror of the inventory
export const baseUnitSchema = z.enum(['g', 'ml', 'un'])
export const supplierPriceSourceSchema = z.enum(['manual', 'entry', 'reversal', 'base_unit_change'])

export const supplierItemRefSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  sku: z.string().nullable(),
  category_name: z.string(),
  unit: unitSchema, // display unit: the unit of `price`
  base_unit: baseUnitSchema,
  is_active: z.boolean(),
})

export const supplierItemSchema = z.object({
  item: supplierItemRefSchema,
  price: z.string().nullable(), // R$ per display unit, 4 places
  price_updated_at: z.iso.datetime({ offset: true }).nullable(),
  price_source: supplierPriceSourceSchema.nullable(),
  linked_at: z.iso.datetime({ offset: true }),
})

export const itemOptionSchema = z.object({
  item: supplierItemRefSchema,
  is_linked: z.boolean(),
  at_supplier_limit: z.boolean(),
})
