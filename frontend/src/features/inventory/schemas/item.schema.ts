// Responses of the item list and summary (Inventory 03 §4).
import { z } from 'zod'

import { categoryRefSchema } from './category.schema'
import { baseUnitSchema, decimalTextSchema, itemKindSchema, stockLevelSchema, unitSchema } from './common.schema'

export const itemListSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  sku: z.string().nullable(),
  category: categoryRefSchema,
  unit: unitSchema,
  stock: decimalTextSchema,
  min_stock: decimalTextSchema.nullable(),
  stock_level: stockLevelSchema,
  // null for cooks (decision 16) and for an item without a known cost (ADR-001: average only)
  average_cost: decimalTextSchema.nullable(),
  stock_value: decimalTextSchema.nullable(),
  is_active: z.boolean(),
  kind: itemKindSchema,
  correction_factor: decimalTextSchema, // 2 places (Inventory 11)
  /** Sold as it comes; raw items only (sales decision 28). */
  is_resale: z.boolean(),
})

export const itemsSummarySchema = z.object({
  total_stock_value: decimalTextSchema.nullable(),
  active_items: z.number().int().nonnegative(),
  below_minimum: z.number().int().nonnegative(),
  pending_limits: z.number().int().nonnegative().optional(),
  active_categories: z.number().int().nonnegative(),
})

// --- detail and registration (Inventory 07 §7.2) --------------------------------------------

export const packageSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  factor: decimalTextSchema, // base unit, 4 places
  factor_display: decimalTextSchema, // display unit, 3 places
  is_active: z.boolean(),
  in_use: z.boolean(),
})

/** An active reservation of a production order (Inventory 14 §5): quantity in the display unit. */
export const itemReservationSchema = z.object({
  origin: z.literal('production'),
  reference_id: z.uuid(),
  reference_code: z.string(),
  quantity: decimalTextSchema,
  created_at: z.iso.datetime({ offset: true }),
})

/** ItemOut of Inventory 02 §4.3. */
export const itemSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  sku: z.string().nullable(),
  description: z.string().nullable(),
  category: categoryRefSchema,
  unit: unitSchema,
  base_unit: baseUnitSchema,
  min_stock: decimalTextSchema.nullable(),
  max_stock: decimalTextSchema.nullable(),
  stock: decimalTextSchema,
  stock_level: stockLevelSchema,
  // valuation_method and current_cost removed (ADR-001)
  average_cost: decimalTextSchema.nullable(),
  /** Information only, never in a value (ADR-001); null without purchases and for cooks. */
  last_purchase_cost: decimalTextSchema.nullable(),
  stock_value: decimalTextSchema.nullable(),
  is_active: z.boolean(),
  /** Only initial balances and reversals: may be deleted or change its base unit (decision 12). */
  is_newly_created: z.boolean(),
  kind: itemKindSchema,
  /** Default correction factor, 2 places: gross ÷ net (Inventory 11). */
  correction_factor: decimalTextSchema,
  /** Sold as it comes; raw items only (sales decision 28). */
  is_resale: z.boolean(),
  packages: z.array(packageSchema),
  /** Production reservations (Inventory 15): sum of the active ones, and the stock left for manual outgoings. */
  reserved_quantity: decimalTextSchema,
  /** Never below zero: a loss may take the balance under the reservations. */
  free_quantity: decimalTextSchema,
  /** Active ones, oldest first. */
  reservations: z.array(itemReservationSchema),
  // Semi-prepared only, null on a raw item (Inventory 17 and 18)
  /** "Sem lote": stock − the lots (production decision 45). */
  unlotted_quantity: decimalTextSchema.nullish(),
  /** In expired lots: out of the free stock (decision 70). */
  expired_quantity: decimalTextSchema.nullish(),
  separated_quantity: decimalTextSchema.nullish(),
  created_at: z.iso.datetime({ offset: true }),
  updated_at: z.iso.datetime({ offset: true }),
})

export const similarItemSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  is_active: z.boolean(),
  is_exact: z.boolean(),
})

// --- history (Inventory 04 §4.8, Inventory 08 §9.6) ------------------------------------------

/** {"field": {"from": old, "to": new}}: strings, numbers, booleans or null, as the audit saves. */
const changeSchema = z.object({ from: z.unknown(), to: z.unknown() })

export const historyEntrySchema = z.object({
  id: z.uuid(),
  entity_type: z.enum(['category', 'item', 'package']),
  entity_id: z.uuid(),
  entity_name: z.string(),
  action: z.enum(['create', 'update', 'deactivate', 'reactivate', 'delete']),
  changes: z.record(z.string(), changeSchema).nullable(),
  actor_name: z.string(),
  created_at: z.iso.datetime({ offset: true }),
})

// --- recipe of a semi-prepared item (Tech-spec 04 §4.3, Inventory 13 §7) ------------------

export const recipeByItemSchema = z.object({
  recipe: z.object({ id: z.uuid(), code: z.string(), name: z.string().min(1), is_active: z.boolean() }),
  unit: unitSchema,
  // null for cooks (decision 31)
  cost_per_unit: decimalTextSchema.nullable(),
})
