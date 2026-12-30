// Responses of the recipe list, the dashboard cards and the usages (Tech-spec 04 §4, 03 §4.8).
import { z } from 'zod'

import { decimalTextSchema, healthSchema, recipeTypeSchema, unitSchema } from './common.schema'
import { shelfLifeSchema } from './conservation-mode.schema'

export const recipeCategoryRefSchema = z.object({ id: z.uuid(), name: z.string().min(1), is_active: z.boolean() })

/** How long a preparation lasts in a conservation mode, by the name of the mode. */
export const recipeListShelfLifeSchema = z.object({ name: z.string().min(1), shelf_life: shelfLifeSchema })

export const recipeListItemSchema = z.object({
  id: z.uuid(),
  code: z.string().min(1),
  name: z.string().min(1),
  recipe_type: recipeTypeSchema,
  category: recipeCategoryRefSchema,
  is_active: z.boolean(),
  // null for cooks (decision 31); per dose on a sub-recipe
  cost_per_portion: decimalTextSchema.nullable(),
  // null on a sub-recipe and for cooks
  menu_price: decimalTextSchema.nullable(),
  cmv_percent: decimalTextSchema.nullable(),
  health: healthSchema.nullable(),
  /** Some ingredient has no cost yet: the costs are lower than real. */
  missing_cost: z.boolean(),
  /** null on a final dish; false shows "Sem validade" (production decision 56). */
  has_shelf_life: z.boolean().nullable(),
  /** The whole recipe, every cost (Tech-spec 31 §5); null for cooks. */
  consolidated_cost: decimalTextSchema.nullable(),
  yield_quantity: decimalTextSchema,
  yield_unit: unitSchema,
  /** Sub-recipe only, per yield_unit; null for cooks. */
  cost_per_unit: decimalTextSchema.nullable(),
  /** By position, the first is the default; null on a final dish. */
  shelf_lives: z.array(recipeListShelfLifeSchema).nullable(),
})

export const recipesSummarySchema = z.object({
  total_recipes: z.number().int().nonnegative(),
  // null without active final dishes, and for cooks
  average_cmv_percent: decimalTextSchema.nullable(),
  average_profit: decimalTextSchema.nullable(),
  /** Active sub-recipes with no shelf life; null outside the production tab (Tech-spec 20 §4.9). */
  without_shelf_life: z.number().int().nonnegative().nullable(),
  /** Active recipes of the type with a missing cost, out of the averages; null for cooks. */
  incomplete_cost: z.number().int().nonnegative().nullable(),
  /** Every recipe of each type, active or not: the numbers of the tabs, whatever the type asked. */
  counts: z.object({ final_dish: z.number().int().nonnegative(), sub_recipe: z.number().int().nonnegative() }),
})

export const recipeUsagesSchema = z.object({
  total: z.number().int().nonnegative(),
  /** The first 20, by name (Tech-spec 03 §4.8). */
  recipes: z.array(
    z.object({ id: z.uuid(), code: z.string(), name: z.string().min(1), recipe_type: recipeTypeSchema }),
  ),
})
