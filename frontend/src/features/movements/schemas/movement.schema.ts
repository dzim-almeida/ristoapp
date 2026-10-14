// Responses of the movements API (Transactions 03 §4). Own schemas: this feature never
// imports from features/inventory (Transactions 05 §4).
import { z } from 'zod'

/** Fixed-point decimal text, signed ("-10.000"), as the API sends it. */
export const decimalTextSchema = z.string().regex(/^-?\d+(\.\d+)?$/)

export const unitSchema = z.enum(['kg', 'g', 'l', 'ml', 'un'])

export const movementTypeSchema = z.enum([
  'initial_balance',
  'reversal',
  'purchase',
  'production_use',
  'waste',
  'stock_adjustment',
])

const movementRefSchema = z.object({ id: z.uuid(), code: z.string() })

export const movementSchema = z.object({
  id: z.uuid(),
  code: z.string(),
  created_at: z.iso.datetime({ offset: true }),
  movement_type: movementTypeSchema,
  item: z.object({
    id: z.uuid(),
    name: z.string(),
    sku: z.string().nullable(),
    category_name: z.string(),
    unit: unitSchema,
  }),
  quantity: decimalTextSchema,
  quantity_unit: z.string(),
  unit_cost: decimalTextSchema.nullable(),
  total_value: decimalTextSchema.nullable(),
  balance_after: decimalTextSchema.nullable(),
  actor_name: z.string(),
  reason: z.string().nullable(),
  notes: z.string().nullable(),
  reversal_of: movementRefSchema.nullable(),
  reversed_by: movementRefSchema.nullable(),
  is_reversible: z.boolean(),
})

export const movementsSummarySchema = z.object({
  purchases_value: decimalTextSchema,
  production_use_value: decimalTextSchema,
  waste_value: decimalTextSchema,
  reversals_count: z.number().int(),
})

/** GET /inventory/categories/options (Inventory 01 §4.2). */
export const categoryOptionSchema = z.object({ id: z.uuid(), name: z.string().min(1) })

// --- items, for the modal (Transactions 06 §7.1) --------------------------------------------------

/** A line of GET /inventory/items, only what the suggestions show. */
export const itemOptionSchema = z.object({
  id: z.uuid(),
  name: z.string(),
  sku: z.string().nullable(),
  category: z.object({ name: z.string() }),
  unit: unitSchema,
  stock: decimalTextSchema,
})

/** GET /inventory/items/{id}: balance, costs and units of the chosen item (Inventory 09 §4.3). */
export const movementItemSchema = z.object({
  id: z.uuid(),
  name: z.string(),
  sku: z.string().nullable(),
  unit: unitSchema,
  base_unit: z.enum(['g', 'ml', 'un']),
  stock: decimalTextSchema,
  average_cost: decimalTextSchema.nullable(),
  last_purchase_cost: decimalTextSchema.nullable(),
  is_active: z.boolean(),
})
