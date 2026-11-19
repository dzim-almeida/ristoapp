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
  // Output of a production order: written only by the production module (Transactions 11)
  'production_output',
  // Consumption of a sale posting: written only by the sales contract (Transactions 16)
  'sale_consumption',
])

/** "production" for lines of a production order, "sales" for a sale posting; null on manual lines. */
export const movementOriginSchema = z.enum(['production', 'sales'])

const movementRefSchema = z.object({ id: z.uuid(), code: z.string() })

/** The production order or the sale posting of a line (Transactions 11 §5, 17): the screen links to it. */
export const movementReferenceSchema = z.object({ id: z.uuid(), code: z.string() })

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
  /** Signed, in the item's display unit; null on lines of a base unit change (Transactions 08 rev. 1). */
  stock_quantity: decimalTextSchema.nullable(),
  unit_cost: decimalTextSchema.nullable(),
  total_value: decimalTextSchema.nullable(),
  balance_after: decimalTextSchema.nullable(),
  actor_name: z.string(),
  reason: z.string().nullable(),
  notes: z.string().nullable(),
  reversal_of: movementRefSchema.nullable(),
  reversed_by: movementRefSchema.nullable(),
  origin: movementOriginSchema.nullable(),
  reference: movementReferenceSchema.nullable(),
  is_reversible: z.boolean(),
  /** Semi-prepared: the lots the line touched, "Sem lote" (lot null) first (Transactions 13). */
  lots: z
    .array(z.object({ lot: z.object({ id: z.uuid(), code: z.string(), expires_at: z.string() }).nullable(), quantity: decimalTextSchema }))
    .optional(),
})

/** A lot of the chosen item (GET /inventory/lots?item_id, Transactions 14 D1). */
export const movementLotSchema = z.object({
  id: z.uuid(),
  code: z.string().min(1),
  item: z.object({ id: z.uuid(), name: z.string() }),
  expires_at: z.string().min(1),
  status: z.enum(['valid', 'expiring', 'expired', 'depleted']),
  balance: decimalTextSchema,
  separated_quantity: decimalTextSchema,
  conservation_mode: z.object({ name: z.string(), temperature_range: z.string() }),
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
/** A package of the item: its factor is in the base unit, as the API records it (decision 41). */
export const movementPackageSchema = z.object({
  id: z.uuid(),
  name: z.string(),
  factor: decimalTextSchema,
  is_active: z.boolean(),
})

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
  // A semi-prepared item never receives a purchase (Inventory 13 §6.5)
  kind: z.enum(['raw', 'semi_prepared']),
  packages: z.array(movementPackageSchema),
  /** Production reservations (Inventory 14): the Saída may take only the free stock. */
  reserved_quantity: decimalTextSchema,
  free_quantity: decimalTextSchema,
  reservations: z.array(z.object({ reference_id: z.uuid(), reference_code: z.string(), quantity: decimalTextSchema })),
  // Semi-prepared only (Inventory 17 and 18): the free line of the Saída (decisions 62 and 70)
  separated_quantity: decimalTextSchema.nullish(),
  expired_quantity: decimalTextSchema.nullish(),
})
