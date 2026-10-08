// Responses of the item list and summary (Inventory 03 §4).
import { z } from 'zod'

import { categoryRefSchema } from './category.schema'
import { decimalTextSchema, stockLevelSchema, unitSchema, valuationMethodSchema } from './common.schema'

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
