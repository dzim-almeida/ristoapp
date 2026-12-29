// "Trocar unidade de medida" (Inventory 64 §6): what the person types and what the API answers.
import { z } from 'zod'

import { compareDecimal } from '@/shared/utils/decimal'

import { ITEM_LIMITS, UNIT_TO_BASE } from '../constants'
import type { Unit } from '../types'
import { decimalTextSchema, unitSchema } from './common.schema'
import { itemSchema } from './item.schema'

// --- responses ------------------------------------------------------------------------------

export const unitChangeRecipeSchema = z.object({
  recipe_id: z.uuid(),
  code: z.string(),
  name: z.string().min(1),
  is_active: z.boolean(),
  old_quantity: decimalTextSchema,
  old_unit: unitSchema,
  /** In `new_unit`, always a base unit (g, ml or un), as the corrections go back. */
  new_quantity: decimalTextSchema,
  new_unit: unitSchema,
  old_line_cost: decimalTextSchema.nullable(),
  new_line_cost: decimalTextSchema.nullable(),
  deviation_percent: decimalTextSchema.nullable(),
  is_zero: z.boolean(),
})

export const unitChangePreviewSchema = z.object({
  /** null while something blocks the change. */
  review_token: z.string().min(1).nullable(),
  item: z.object({
    id: z.uuid(),
    name: z.string().min(1),
    unit: unitSchema,
    stock: decimalTextSchema,
    average_cost: decimalTextSchema.nullable(),
    stock_value: decimalTextSchema,
  }),
  new_item: z.object({
    name: z.string().min(1),
    unit: unitSchema,
    stock: decimalTextSchema,
    average_cost: decimalTextSchema.nullable(),
    stock_value: decimalTextSchema,
    min_stock: decimalTextSchema.nullable(),
    max_stock: decimalTextSchema.nullable(),
  }),
  /** 1 new_unit = equivalent_quantity equivalent_unit; rounded when not is_exact. */
  conversion: z.object({
    new_unit: unitSchema,
    equivalent_quantity: decimalTextSchema,
    equivalent_unit: unitSchema,
    is_exact: z.boolean(),
  }),
  old_item_name: z.string().min(1),
  lost_packages: z.array(z.string()),
  suppliers: z.array(z.object({ name: z.string(), old_price: decimalTextSchema.nullable(), new_price: decimalTextSchema.nullable() })),
  recipes: z.array(unitChangeRecipeSchema),
  moved: z.object({
    purchases: z.number().int().nonnegative(),
    purchase_lists: z.number().int().nonnegative(),
    count_groups: z.number().int().nonnegative(),
    open_counts: z.number().int().nonnegative(),
    production_orders: z.number().int().nonnegative(),
  }),
  blocks: z.array(z.object({ code: z.string(), message: z.string() })),
})

export const unitChangedSchema = z.object({ old_item_id: z.uuid(), item: itemSchema })

export type UnitChangePreview = z.infer<typeof unitChangePreviewSchema>
export type UnitChangeRecipe = z.infer<typeof unitChangeRecipeSchema>
export type UnitChanged = z.infer<typeof unitChangedSchema>

// --- form -----------------------------------------------------------------------------------

export interface UnitChangeValues {
  unit: Unit | null
  /** With stock: what it is worth in the new unit. Without: what one new unit is worth in `equivalentUnit`. */
  quantity: string | null
  equivalentUnit: Unit
}

export type UnitChangeConversion =
  | { unit: Unit; new_quantity: string }
  | { unit: Unit; equivalent: { quantity: string; unit: Unit } }

export type UnitChangePayload = UnitChangeConversion & {
  review_token: string
  recipes: { recipe_id: string; quantity: string }[]
  password: string
}

const POSITIVE_MESSAGE = 'Informe uma quantidade maior que zero.'

/** g and ml have no decimal places; the others take 3 (the rule of the movements). */
export const quantityPlaces = (unit: Unit): number => (unit === 'g' || unit === 'ml' ? 0 : 3)

/** The first message about a typed quantity, or null when it is fine. */
export function quantityError(quantity: string, unit: Unit): string | null {
  const parsed = decimalTextSchema.safeParse(quantity)
  if (!parsed.success || compareDecimal(quantity, '0') <= 0) return POSITIVE_MESSAGE
  if (compareDecimal(quantity, ITEM_LIMITS.quantityMax) > 0) return 'A quantidade pode ir até 999.999,999.'
  const places = (quantity.split('.')[1] ?? '').replace(/0+$/, '').length
  if (places > quantityPlaces(unit)) return 'Use g e ml sem casas decimais, e as outras unidades com até 3.'
  return null
}

/** What was typed as the API takes it; null while there is nothing to ask. */
export function parseUnitChange(
  { unit, quantity, equivalentUnit }: UnitChangeValues,
  hasStock: boolean,
): { conversion: UnitChangeConversion | null; error: string | null } {
  if (!unit || quantity === null || UNIT_TO_BASE[unit].base === UNIT_TO_BASE[equivalentUnit].base) return { conversion: null, error: null }
  const error = quantityError(quantity, hasStock ? unit : equivalentUnit)
  if (error) return { conversion: null, error }
  return {
    conversion: hasStock ? { unit, new_quantity: quantity } : { unit, equivalent: { quantity, unit: equivalentUnit } },
    error: null,
  }
}

/** Quantities the person typed on the recipes, by recipe id; null is an emptied field. */
export type RecipeCorrections = Record<string, string | null>

/** Why a recipe holds the confirmation back; null when it does not. */
export function recipeError(recipe: UnitChangeRecipe, corrections: RecipeCorrections): string | null {
  if (!(recipe.recipe_id in corrections)) return recipe.is_zero ? 'A quantidade ficou zerada. Informe a nova.' : null
  const typed = corrections[recipe.recipe_id] ?? null
  return typed === null ? POSITIVE_MESSAGE : quantityError(typed, recipe.new_unit)
}

/** Did the person change the quantity the system proposed? */
export function isCorrected(recipe: UnitChangeRecipe, corrections: RecipeCorrections): boolean {
  const typed = corrections[recipe.recipe_id]
  return typed != null && compareDecimal(typed, recipe.new_quantity) !== 0
}

/** Only the changed quantities go to the API. */
export function correctedRecipes(recipes: UnitChangeRecipe[], corrections: RecipeCorrections): UnitChangePayload['recipes'] {
  return recipes
    .filter((recipe) => isCorrected(recipe, corrections))
    .map((recipe) => ({ recipe_id: recipe.recipe_id, quantity: corrections[recipe.recipe_id] as string }))
}
