// Responses of the production orders (Production 03 §5).
import { z } from 'zod'

// A lot as other records point to it; lot.schema.ts reuses it
export const lotRefSchema = z.object({ id: z.uuid(), code: z.string().min(1), item_name: z.string().min(1), expires_at: z.string().min(1) })

/** Fixed-point decimal text, as the API sends it (api-contract §3). Never parsed into Number. */
export const decimalTextSchema = z.string().regex(/^-?\d+(\.\d+)?$/)

export const orderStatusSchema = z.enum(['pending', 'completed', 'cancelled'])
export const cancelKindSchema = z.enum(['unused', 'loss'])
/** Unit of control of a sub-recipe. */
export const controlUnitSchema = z.enum(['kg', 'l', 'un'])
export const unitSchema = z.enum(['kg', 'g', 'l', 'ml', 'un'])

export const recipeRefSchema = z.object({
  id: z.uuid(),
  code: z.string().min(1),
  name: z.string().min(1),
  category_name: z.string(),
})

export const orderListItemSchema = z.object({
  id: z.uuid(),
  code: z.string().min(1),
  created_at: z.string().min(1),
  recipe: recipeRefSchema,
  unit: controlUnitSchema,
  planned_quantity: decimalTextSchema,
  // "Rendido": null while pending and when cancelled
  actual_quantity: decimalTextSchema.nullable(),
  status: orderStatusSchema,
  cancel_kind: cancelKindSchema.nullable(),
  /** Completed with a yield below −20% (decision 14). */
  low_yield: z.boolean(),
  yield_variance_percent: decimalTextSchema.nullable(),
  author_name: z.string().min(1),
  /** Who closed a closed order, who opened a pending one (operational decision 48). */
  responsible_name: z.string().min(1),
  /** Pending with semi-prepared items: "Falta separar" or "Separado" (V6). */
  separation_status: z.enum(['separated', 'missing']).nullable(),
  /** The lot of a completion (Production 07). */
  lot: lotRefSchema.nullable(),
})

export const ordersSummarySchema = z.object({
  pending_count: z.number().int().nonnegative(),
  completed_count: z.number().int().nonnegative(),
  cancelled_count: z.number().int().nonnegative(),
})

// --- detail and closing (Production 06) -------------------------------------------------------

export const lossCategorySchema = z.enum(['burn', 'contamination', 'weighing_error', 'other'])

const orderItemRefSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  unit: unitSchema,
  kind: z.enum(['raw', 'semi_prepared']),
  is_active: z.boolean(),
})

/** A lot (null = "Sem lote") an item comes from: planned or consumed (V3). */
export const consumedLotSchema = z.object({
  lot: lotRefSchema.nullable(),
  quantity: decimalTextSchema,
  /** Planned: "Porção 1 de 6" from the separation; consumed: null. */
  portions_label: z.string().nullable(),
})

const shelfLifeSchema = z.object({ value: z.number().int(), unit: z.enum(['hours', 'days']), hours: z.number().int() })

/** A conservation mode copied at the opening (decision 57). */
export const orderShelfLifeSchema = z.object({
  conservation_mode_id: z.uuid(),
  name: z.string().min(1),
  temperature_range: z.string(),
  shelf_life: shelfLifeSchema,
})

/** The lot of a completed order (Production 07). */
export const orderLotSchema = z.object({
  id: z.uuid(),
  code: z.string().min(1),
  expires_at: z.string().min(1),
  status: z.enum(['valid', 'expiring', 'expired', 'depleted']),
  conservation_mode: z.object({ name: z.string().min(1), temperature_range: z.string(), shelf_life: shelfLifeSchema }),
  label_count: z.number().int().nonnegative(),
  balance: decimalTextSchema,
  limited_by: lotRefSchema.nullable(),
  origin_unlotted: z.boolean(),
})

export const orderItemSchema = z.object({
  item: orderItemRefSchema,
  required_quantity: decimalTextSchema,
  // Only while pending: the physical balance now and its status
  balance_quantity: decimalTextSchema.nullable(),
  status: z.enum(['available', 'partial', 'missing']).nullable(),
  // R$ posted at the closing; null for cooks and before it
  posted_total_value: decimalTextSchema.nullable(),
  posted_unit_cost: decimalTextSchema.nullable(),
  // Semi-prepared items (Production 07, V3): coverage while pending, lots consumed when completed
  separated_quantity: decimalTextSchema.nullable(),
  missing_quantity: decimalTextSchema.nullable(),
  /** "Leia primeiro" (decision 60); pending only. */
  suggested_lot: lotRefSchema.nullable(),
  /** What the PVPS would consume from the separated now. */
  planned_lots: z.array(consumedLotSchema),
  consumed_lots: z.array(consumedLotSchema),
})

/** OrderOut of Production 03 §5: the list item plus the detail. */
export const orderSchema = orderListItemSchema.extend({
  recipe_yield_quantity: decimalTextSchema,
  output_item: orderItemRefSchema,
  closed_at: z.string().nullable(),
  closed_by_name: z.string().nullable(),
  loss_category: lossCategorySchema.nullable(),
  justification: z.string().nullable(),
  items: z.array(orderItemSchema),
  // Values in R$ (decision 26): null for cooks
  real_cost: decimalTextSchema.nullable(),
  real_unit_cost: decimalTextSchema.nullable(),
  theoretical_cost: decimalTextSchema.nullable(),
  theoretical_unit_cost: decimalTextSchema.nullable(),
  theoretical_missing_cost: z.boolean().nullable(),
  loss_cost: decimalTextSchema.nullable(),
  /** Copied at the opening; empty on an order from before the lots. */
  shelf_lives: z.array(orderShelfLifeSchema),
  /** The full lot of a completion (Production 07). */
  lot: orderLotSchema.nullable(),
})

/** ClosedOrderOut of Production 02 §5. */
export const closedOrderSchema = z.object({
  id: z.uuid(),
  code: z.string().min(1),
  status: orderStatusSchema,
  cancel_kind: cancelKindSchema.nullable(),
  actual_quantity: decimalTextSchema.nullable(),
  yield_variance_percent: decimalTextSchema.nullable(),
  /** The lot of a completion: the labels preview opens on it (Production 10 D3). */
  lot: orderLotSchema.nullable(),
})

/** A recipe category of the filter (GET /recipes/categories/options). */
export const categoryOptionSchema = z.object({ id: z.uuid(), name: z.string().min(1) })
