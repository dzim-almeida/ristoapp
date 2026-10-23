import type { z } from 'zod'

import type {
  recipeCategoryFormSchema,
  recipeCategoryOptionSchema,
  recipeCategorySchema,
  suggestedRecipeCategoriesSchema,
} from './schemas/category.schema'
import type { healthSchema, recipeTypeSchema, unitSchema } from './schemas/common.schema'
import type { recipeListItemSchema, recipesSummarySchema, recipeUsagesSchema } from './schemas/recipe-list.schema'
import type {
  finalDishFinancialsSchema,
  itemKindSchema,
  itemOptionSchema,
  marginBandSchema,
  recipeCostingSchema,
  recipeLineSchema,
  recipeSchema,
  stockLevelSchema,
  subRecipeFinancialsSchema,
} from './schemas/recipe.schema'

export type Unit = z.infer<typeof unitSchema>
export type RecipeType = z.infer<typeof recipeTypeSchema>
export type Health = z.infer<typeof healthSchema>

// Same shape as the other lists: features do not import each other (frontend rule §3)
export interface PaginationMeta {
  page: number
  page_size: number
  total_items: number
  total_pages: number
}

export interface Paginated<T> {
  data: T[]
  meta: PaginationMeta
}

// --- categories (Tech-spec 05) ---------------------------------------------------------------

export type RecipeCategory = z.infer<typeof recipeCategorySchema>
export type RecipeCategoryOption = z.infer<typeof recipeCategoryOptionSchema>
export type SuggestedRecipeCategories = z.infer<typeof suggestedRecipeCategoriesSchema>
export type RecipeCategoryFormValues = z.input<typeof recipeCategoryFormSchema>

export interface RecipeCategoryFilters {
  /** '' = no search */
  search: string
  /** null = every category (the API default) */
  status: 'active' | 'inactive' | null
  page: number
}

/** Actions of a row of the category table (Tech-spec 05 §10). */
export type RecipeCategoryAction =
  | { kind: 'rename' }
  | { kind: 'deactivate' }
  | { kind: 'reactivate' }
  | { kind: 'delete' }

// --- dashboard (Tech-spec 06) ------------------------------------------------------------------

export type RecipeListItem = z.infer<typeof recipeListItemSchema>
export type RecipesSummary = z.infer<typeof recipesSummarySchema>
export type RecipeUsages = z.infer<typeof recipeUsagesSchema>

export interface RecipesFilters {
  /** '' = no search */
  search: string
  categoryId: string | null
  type: RecipeType | null
  /** null = active and inactive (decision 26) */
  status: 'active' | 'inactive' | null
  /** Never for cooks: the API refuses it (Tech-spec 04 §4.4) */
  health: Health | null
  page: number
}

/** Actions of a row of the recipe table (Tech-spec 06 §9.5); "Ver" is a link. */
export type RecipeAction = { kind: 'deactivate' } | { kind: 'reactivate' }

// --- recipe form (Tech-spec 07) ----------------------------------------------------------------

export type Recipe = z.infer<typeof recipeSchema>
export type RecipeLine = z.infer<typeof recipeLineSchema>
export type FinalDishFinancials = z.infer<typeof finalDishFinancialsSchema>
export type SubRecipeFinancials = z.infer<typeof subRecipeFinancialsSchema>
export type RecipeCosting = z.infer<typeof recipeCostingSchema>
export type ItemOption = z.infer<typeof itemOptionSchema>
export type ItemKind = z.infer<typeof itemKindSchema>
export type StockLevel = z.infer<typeof stockLevelSchema>
export type MarginBand = z.infer<typeof marginBandSchema>

/** Which of net and factor the user typed last: it goes to the API (decision 12). */
export type LastEdited = 'net' | 'factor'

/** A composition line of the form. Decimals as fixed-point text, null while empty. */
export interface CompositionLineValues {
  itemId: string
  // Shown on the row only, never sent
  itemName: string
  itemUnit: Unit
  kind: ItemKind
  stockLevel: StockLevel
  isActive: boolean
  unit: Unit
  gross: string | null
  net: string | null
  factor: string | null
  lastEdited: LastEdited
}

/** Values of the recipe form (Tech-spec 07 §6.2). Decimals as fixed-point text, null while empty. */
export interface RecipeFormValues {
  recipeType: RecipeType
  name: string
  categoryId: string | null
  description: string
  /** Integer text, '' while empty. */
  portions: string
  yieldQuantity: string | null
  /** Final dish only. */
  yieldUnit: Unit | null
  /** Final dish only; free text with suggestions (decision 24). */
  servingContainer: string
  items: CompositionLineValues[]
  steps: string[]
  /** Two digits each, '' while empty (decision 39). */
  prepTime: { hours: string; minutes: string }
  laborCost: string | null
  // final dish (Tech-spec 07)
  additionalCosts: string | null
  otherFees: string | null
  markup: string | null
  menuPrice: string | null
}

/** Body of POST /recipes/recipes for a final dish (Tech-spec 03 §4.1). */
export interface RecipeLinePayload {
  inventory_item_id: string
  unit: Unit
  gross_quantity: string
  net_quantity?: string
  correction_factor?: string
}

export interface FinalDishPayload {
  recipe_type: 'final_dish'
  name: string
  category_id: string
  serving_container: string | null
  yield_quantity: string
  yield_unit: Unit
  portions: number
  prep_time_minutes: number | null
  description: string | null
  items: RecipeLinePayload[]
  steps: string[]
  labor_cost: string
  additional_costs: string
  other_fees: string
  markup: string
  menu_price: string
}

/** Body of PATCH /recipes/recipes/{id}: only what changed (Tech-spec 03 §4.6). */
export type RecipePatch = Partial<Omit<FinalDishPayload, 'recipe_type'>>

/** Body of POST /recipes/recipes/costing: everything optional but the type (Tech-spec 03 D1). */
export interface CostingPayload {
  recipe_type: RecipeType
  items: { inventory_item_id: string; unit: Unit; gross_quantity: string }[]
  portions?: number
  yield_quantity?: string
  labor_cost?: string
  additional_costs?: string
  other_fees?: string
  markup?: string
  menu_price?: string
}
