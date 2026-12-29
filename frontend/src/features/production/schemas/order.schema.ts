// Responses of the production orders (Production 03 §5; Production 20 and 21: no reservation, no
// stock figure for the cook, the readings of the order).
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
  // No separation status: the order reserves nothing (count decisions 88 and 89)
  /** The lot of a completion (Production 07). */
  lot: lotRefSchema.nullable(),
})

export const ordersSummarySchema = z.object({
  pending_count: z.number().int().nonnegative(),
  completed_count: z.number().int().nonnegative(),
  cancelled_count: z.number().int().nonnegative(),
})

// --- detail and closing (Production 06) -------------------------------------------------------

/** The five causes of a declared loss, and burn and weighing_error of before, kept for the history
 * (Production 20 D1). The form offers the five only. */
export const lossCategorySchema = z.enum(['spoiled', 'dropped', 'contamination', 'prep_error', 'other', 'burn', 'weighing_error'])
export const lossCauseSchema = z.enum(['spoiled', 'dropped', 'contamination', 'prep_error', 'other'])

const orderItemRefSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  unit: unitSchema,
  kind: z.enum(['raw', 'semi_prepared']),
  is_active: z.boolean(),
})

/** A lot (null = "Sem lote") an item came from, net of what came back (V3). */
export const consumedLotSchema = z.object({
  lot: lotRefSchema.nullable(),
  quantity: decimalTextSchema,
})

/** A return or a leftover of a reading (Inventory 30). */
export const labelReturnEntrySchema = z.object({
  kind: z.enum(['return', 'leftover']),
  quantity: decimalTextSchema,
  actor_name: z.string().min(1),
  justification: z.string().nullable(),
  created_at: z.string().min(1),
})

/** LabelUseOut of Inventory 30: a reading of a label, here inside an order or of a lot. Own copy:
 * features do not import each other. */
export const labelUseSchema = z.object({
  id: z.uuid(),
  lot: lotRefSchema,
  portion_number: z.number().int().positive(),
  portion_label: z.string().min(1),
  unit: unitSchema,
  /** The quantity of this reading (Inventory 38). */
  quantity: decimalTextSchema,
  /** Old returns and leftovers only: history. */
  returned_quantity: decimalTextSchema,
  actor_name: z.string().min(1),
  used_at: z.string().min(1),
  /** The order it was read in. */
  reference: z.object({ id: z.uuid(), code: z.string() }).nullable(),
  returns: z.array(labelReturnEntrySchema),
  /** The reading line was reversed by the admin (count decision 152): the "Estornada" seal. */
  reversed: z.boolean(),
  /** Admin only: the "Estornar leitura" of the lot (Production 23 §10.5). */
  can_reverse: z.boolean(),
  /** The error code when the admin cannot reverse it; null when it can. */
  reversal_refusal: z.string().nullable(),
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
  /** Admin and stockist only: the cook and the device never see what is left (count decision 122). */
  balance: decimalTextSchema.optional(),
  limited_by: lotRefSchema.nullable(),
  /** "Origem não informada": a semi-prepared item without any reading (count decision 91). */
  origin_unlotted: z.boolean(),
  /** A label read in the order was given back after it (count decision 125). */
  origin_corrected: z.boolean(),
})

/** OrderItemOut and OrderItemCookOut in one schema: the R$ fields only come to admin and stockist (D5). */
export const orderItemSchema = z.object({
  item: orderItemRefSchema,
  required_quantity: decimalTextSchema,
  /** Read in the order and not given back; semi-prepared only. */
  read_quantity: decimalTextSchema.nullable(),
  /** Pending and semi-prepared: the lots that expire first (count decision 89). */
  use_first: z.array(lotRefSchema),
  consumed_lots: z.array(consumedLotSchema),
  // R$ posted at the closing: absent for cooks and the device, null before it
  posted_total_value: decimalTextSchema.nullable().optional(),
  posted_unit_cost: decimalTextSchema.nullable().optional(),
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
  /** Cancelled with loss: raw items the ledger did not have, names only (122, Production 22). */
  loss_short: z.array(z.object({ id: z.uuid(), name: z.string().min(1) })),
  // Values in R$ (decision 26): absent for cooks and the device (D5)
  real_cost: decimalTextSchema.nullable().optional(),
  real_unit_cost: decimalTextSchema.nullable().optional(),
  /** "Custo incompleto": some item without any cost counted as zero. */
  real_missing_cost: z.boolean().nullable().optional(),
  theoretical_cost: decimalTextSchema.nullable().optional(),
  theoretical_unit_cost: decimalTextSchema.nullable().optional(),
  theoretical_missing_cost: z.boolean().nullable().optional(),
  loss_cost: decimalTextSchema.nullable().optional(),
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
