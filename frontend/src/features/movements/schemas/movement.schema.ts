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
  // Consumption of a sale posting: history only, the sales no longer write (Sales 20)
  'sale_consumption',
  // A validated count: what it takes out and what it puts back (count decision 83)
  'count_consumption',
  'count_surplus',
  // A label read and a label or leftover put back (Inventory 30)
  'label_use',
  'label_return',
  // A new average cost typed by hand: quantity zero, the value is the stock value difference (Inventory 60)
  'cost_adjustment',
  // The stock left an item whose unit changed and entered the one that took its place (Inventory 62)
  'unit_change',
])

/** Who wrote the line through a contract: a production order, a sale posting, a stock count or a purchase; null on manual lines. */
export const movementOriginSchema = z.enum(['production', 'sales', 'stock_count', 'purchasing'])

/** Raw or semi-prepared: splits the count consumption (Inventory 36). */
export const itemKindSchema = z.enum(['raw', 'semi_prepared'])

const movementRefSchema = z.object({ id: z.uuid(), code: z.string() })

/** The production order or the sale posting of a line (Transactions 11 §5, 17): the screen links to it. */
export const movementReferenceSchema = z.object({ id: z.uuid(), code: z.string() })

export const movementSchema = z.object({
  id: z.uuid(),
  code: z.string(),
  created_at: z.iso.datetime({ offset: true }),
  /** When the fact happened: the receipt of an Entrada (count decision 130). */
  effective_at: z.iso.datetime({ offset: true }),
  movement_type: movementTypeSchema,
  item: z.object({
    id: z.uuid(),
    name: z.string(),
    sku: z.string().nullable(),
    category_name: z.string(),
    unit: unitSchema,
    kind: itemKindSchema,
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
  /** The reversal a cost adjustment line compensates (Transactions 25); null on the hand-made ones and on the rest. */
  compensates: movementRefSchema.nullable(),
  origin: movementOriginSchema.nullable(),
  reference: movementReferenceSchema.nullable(),
  is_reversible: z.boolean(),
  /** Semi-prepared: the lots the line touched, "Sem lote" (lot null) first (Transactions 13). */
  lots: z
    .array(z.object({ lot: z.object({ id: z.uuid(), code: z.string(), expires_at: z.string() }).nullable(), quantity: decimalTextSchema }))
    .optional(),
})

/** GET /inventory/movements/{id}/reversal/preview: what the reversal leaves (Transactions 25 §4.1). */
export const reversalPreviewSchema = z.object({
  /** The average cost was set by hand after the line: the reversal keeps it. */
  cost_adjusted: z.boolean(),
  unit: unitSchema,
  stock_after: decimalTextSchema,
  average_cost_after: decimalTextSchema.nullable(),
  stock_value_after: decimalTextSchema,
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
  category: z.object({ name: z.string() }).nullable(), // optional since Inventory 47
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
  // Semi-prepared only (Inventory 17); the reservations and the separation left with Stock-Count 22
  expired_quantity: decimalTextSchema.nullish(),
  /** When a validated count last measured it: an Entrada received before it shows up in the next count (J03). */
  last_counted_at: z.iso.datetime({ offset: true }).nullish(),
})
