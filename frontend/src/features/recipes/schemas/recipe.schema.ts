// The recipe as the API answers it, its costing preview and the items offered for the
// composition (Tech-spec 03 §4.5, §4.8; Tech-spec 07 §6.1).
import { z } from 'zod'

import { decimalTextSchema, healthSchema, recipeTypeSchema, unitSchema } from './common.schema'
import { shelfLifeSchema } from './conservation-mode.schema'
import { recipeCategoryRefSchema } from './recipe-list.schema'

export const itemKindSchema = z.enum(['raw', 'semi_prepared'])
export const stockLevelSchema = z.enum(['out_of_stock', 'critical', 'low', 'ideal', 'excess'])
export const marginBandSchema = z.enum(['critical', 'regular', 'target'])

export const recipeLineSchema = z.object({
  id: z.uuid(),
  position: z.number().int(),
  inventory_item: z.object({
    id: z.uuid(),
    name: z.string().min(1),
    kind: itemKindSchema,
    unit: unitSchema,
    is_active: z.boolean(),
    stock_level: stockLevelSchema,
    sub_recipe_id: z.uuid().nullable(),
  }),
  unit: unitSchema,
  gross_quantity: decimalTextSchema,
  net_quantity: decimalTextSchema,
  correction_factor: decimalTextSchema,
  // null for cooks (decision 31)
  cost: decimalTextSchema.nullable(),
  missing_cost: z.boolean(),
})

/** Every value may be null in the preview while its input is missing (Tech-spec 03 §4.8). */
export const finalDishFinancialsSchema = z.object({
  ingredients_cost: decimalTextSchema,
  cost_per_portion: decimalTextSchema.nullable(),
  labor_cost: decimalTextSchema,
  additional_costs: decimalTextSchema,
  other_fees: decimalTextSchema,
  consolidated_cost: decimalTextSchema,
  consolidated_cost_per_portion: decimalTextSchema.nullable(),
  markup: decimalTextSchema.nullable(),
  suggested_price: decimalTextSchema.nullable(),
  menu_price: decimalTextSchema.nullable(),
  profit: decimalTextSchema.nullable(),
  margin_percent: decimalTextSchema.nullable(),
  margin_band: marginBandSchema.nullable(),
  cmv_percent: decimalTextSchema.nullable(),
  health: healthSchema.nullable(),
})

export const subRecipeFinancialsSchema = z.object({
  ingredients_cost: decimalTextSchema,
  cost_per_portion: decimalTextSchema.nullable(),
  ingredients_cost_per_unit: decimalTextSchema.nullable(),
  labor_cost: decimalTextSchema,
  losses_cost: decimalTextSchema,
  consolidated_cost: decimalTextSchema,
  cost_per_unit: decimalTextSchema.nullable(),
  cost_per_dose: decimalTextSchema.nullable(),
})

/** A conservation mode of a sub-recipe (Tech-spec 10 §5). */
export const shelfLifeLineSchema = z.object({
  conservation_mode_id: z.uuid(),
  name: z.string().min(1),
  temperature_range: z.string(),
  /** The mode may have been inactivated after. */
  is_active: z.boolean(),
  shelf_life: shelfLifeSchema,
  /** Ceiling of the mode now ("Teto do modo"). */
  max_shelf_life: shelfLifeSchema.nullable(),
})

// No discriminator in the API: each financial has fields the other lacks
const financialsSchema = z.union([finalDishFinancialsSchema, subRecipeFinancialsSchema])

export const recipeSchema = z.object({
  id: z.uuid(),
  code: z.string().min(1),
  recipe_type: recipeTypeSchema,
  name: z.string().min(1),
  category: recipeCategoryRefSchema,
  is_active: z.boolean(),
  serving_container: z.string().nullable(),
  description: z.string().nullable(),
  yield_quantity: decimalTextSchema,
  yield_unit: unitSchema,
  portions: z.number().int(),
  prep_time_minutes: z.number().int().nullable(),
  /** The semi-prepared item of a sub-recipe. */
  inventory_item: z.object({ id: z.uuid(), unit: unitSchema, is_active: z.boolean() }).nullable(),
  items: z.array(recipeLineSchema),
  steps: z.array(z.object({ position: z.number().int(), text: z.string() })),
  /** By position; empty on a final dish and on an old sub-recipe (Tech-spec 10). */
  shelf_lives: z.array(shelfLifeLineSchema),
  missing_cost: z.boolean(),
  financials: financialsSchema.nullable(),
  created_at: z.iso.datetime({ offset: true }),
  updated_at: z.iso.datetime({ offset: true }),
})

export const recipeCostingSchema = z.object({
  items: z.array(
    z.object({
      inventory_item_id: z.uuid(),
      // null: unknown item or a unit of another quantity, out of the sum
      cost: decimalTextSchema.nullable(),
      missing_cost: z.boolean(),
      sub_recipe_id: z.uuid().nullable(),
    }),
  ),
  ingredients_cost: decimalTextSchema,
  financials: financialsSchema,
})

/** An item of GET /inventory/items, with only what the composition needs (Tech-spec 07 §7). */
export const itemOptionSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  category: z.object({ name: z.string() }),
  unit: unitSchema,
  kind: itemKindSchema,
  /** Default correction factor of the item (Inventory 11). */
  correction_factor: decimalTextSchema,
  stock_level: stockLevelSchema,
  is_active: z.boolean(),
})

/** Suggestions of a new recipe from the restaurant parameters (Tech-spec 17): the default markup. */
export const recipeDefaultsSchema = z.object({ default_markup: decimalTextSchema })
