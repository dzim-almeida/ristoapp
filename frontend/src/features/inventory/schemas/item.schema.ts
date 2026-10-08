// Responses of the item list and summary (Inventory 03 §4).
import { z } from 'zod'

import { categoryRefSchema } from './category.schema'
import { baseUnitSchema, decimalTextSchema, stockLevelSchema, unitSchema, valuationMethodSchema } from './common.schema'

export const itemListSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  sku: z.string().nullable(),
  category: categoryRefSchema,
  unit: unitSchema,
  valuation_method: valuationMethodSchema,
  stock: decimalTextSchema,
  min_stock: decimalTextSchema,
  stock_level: stockLevelSchema,
  // null for cooks (decision 16) and for an item without a known cost
  current_cost: decimalTextSchema.nullable(),
  stock_value: decimalTextSchema.nullable(),
  is_active: z.boolean(),
})

export const itemsSummarySchema = z.object({
  total_stock_value: decimalTextSchema.nullable(),
  active_items: z.number().int().nonnegative(),
  below_minimum: z.number().int().nonnegative(),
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

/** ItemOut of Inventory 02 §4.3. */
export const itemSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  sku: z.string().nullable(),
  description: z.string().nullable(),
  category: categoryRefSchema,
  unit: unitSchema,
  base_unit: baseUnitSchema,
  valuation_method: valuationMethodSchema,
  min_stock: decimalTextSchema,
  max_stock: decimalTextSchema,
  stock: decimalTextSchema,
  stock_level: stockLevelSchema,
  current_cost: decimalTextSchema.nullable(),
  stock_value: decimalTextSchema.nullable(),
  is_active: z.boolean(),
  /** Only initial balances and reversals: may be deleted or change its base unit (decision 12). */
  is_newly_created: z.boolean(),
  packages: z.array(packageSchema),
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
