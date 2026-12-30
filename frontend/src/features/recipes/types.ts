import type { z } from 'zod'

import type {
  recipeCategoryFormSchema,
  recipeCategoryOptionSchema,
  recipeCategorySchema,
  recipeGroupSchema,
  suggestedRecipeCategoriesSchema,
} from './schemas/category.schema'
import type {
  conservationModeOptionSchema,
  conservationModeSchema,
  shelfLifeUnitSchema,
  suggestedConservationModesSchema,
} from './schemas/conservation-mode.schema'
import type { healthSchema, recipeTypeSchema, unitSchema } from './schemas/common.schema'
import type {
  importDishSchema,
  importIssueSchema,
  importPreviewSchema,
  importProductionSchema,
  importResultSchema,
  importStatusSchema,
} from './schemas/import.schema'
import type { recipeHistoryEntrySchema } from './schemas/recipe-history.schema'
import type { recipeListItemSchema, recipeListShelfLifeSchema, recipesSummarySchema, recipeUsagesSchema } from './schemas/recipe-list.schema'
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
import type { singleDishPreviewSchema } from './schemas/single-dish.schema'

export type Unit = z.infer<typeof unitSchema>
export type RecipeType = z.infer<typeof recipeTypeSchema>
export type Health = z.infer<typeof healthSchema>
/** The bands of the list filter plus the dishes with none, because a cost is missing (Tech-spec 31). */
export type HealthFilter = Health | 'incomplete'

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

export type RecipeGroup = z.infer<typeof recipeGroupSchema>
export type RecipeCategory = z.infer<typeof recipeCategorySchema>
export type RecipeCategoryOption = z.infer<typeof recipeCategoryOptionSchema>
export type SuggestedRecipeCategories = z.infer<typeof suggestedRecipeCategoriesSchema>
export type RecipeCategoryFormValues = z.input<typeof recipeCategoryFormSchema>

export interface RecipeCategoryFilters {
  /** The tab: the group whose categories are listed (Tech-spec 21 §5.3). */
  group: RecipeGroup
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
  | { kind: 'unlink' }
  | { kind: 'delete' }

// --- conservation modes (Tech-spec 11) ------------------------------------------------------

export type ConservationMode = z.infer<typeof conservationModeSchema>
export type ConservationModeOption = z.infer<typeof conservationModeOptionSchema>
export type SuggestedConservationModes = z.infer<typeof suggestedConservationModesSchema>
export type ShelfLifeUnit = z.infer<typeof shelfLifeUnitSchema>

export interface ConservationModeFilters {
  /** '' = no search */
  search: string
  /** null = every mode */
  status: 'active' | 'inactive' | null
  page: number
}

/** Actions of a row of the conservation mode table (Tech-spec 11 §10). */
export type ConservationModeAction =
  | { kind: 'edit' }
  | { kind: 'deactivate' }
  | { kind: 'reactivate' }
  | { kind: 'delete' }

/** A line of the "Validade" block: a mode and how long the sub-recipe lasts in it. */
export interface ShelfLifeLineValues {
  /** null while no mode was chosen. */
  modeId: string | null
  /** Whole number as text, '' while empty. */
  value: string
  unit: ShelfLifeUnit
  /** Ceiling of the mode in hours (local check; the API confirms). Never sent. */
  maxHours: number | null
}

export interface ShelfLifeLinePayload {
  conservation_mode_id: string
  value: number
  unit: ShelfLifeUnit
}

// --- dashboard (Tech-spec 06) ------------------------------------------------------------------

export type RecipeListItem = z.infer<typeof recipeListItemSchema>
export type RecipeListShelfLife = z.infer<typeof recipeListShelfLifeSchema>
export type RecipesSummary = z.infer<typeof recipesSummarySchema>
export type RecipeUsages = z.infer<typeof recipeUsagesSchema>

export interface RecipesFilters {
  /** '' = no search */
  search: string
  categoryId: string | null
  /** The tab. null only on the shared device, which lists every type (Tech-spec 21 D7). */
  type: RecipeType | null
  /** null = active and inactive (decision 26) */
  status: 'active' | 'inactive' | null
  /** Never for cooks: the API refuses it (Tech-spec 04 §4.4) */
  health: HealthFilter | null
  page: number
}

/** What a cell of the table, or a line of the phone card, shows of a recipe (Tech-spec 36 §6.1). */
export type RecipeListValueKey = 'cost' | 'price' | 'cmv' | 'total' | 'yield' | 'unitCost' | 'shelfLife' | 'type'

/** What the page does with a recipe; "Ver detalhes", "Editar" and "Duplicar" are links. */
export type RecipeAction = { kind: 'deactivate' } | { kind: 'reactivate' } | { kind: 'delete' }
/** What the actions need: a row of the list or the recipe of the detail. */
export type RecipeRef = Pick<RecipeListItem, 'id' | 'name' | 'recipe_type' | 'is_active'>

export type RecipeHistoryEntry = z.infer<typeof recipeHistoryEntrySchema>

// --- import (Tech-spec 29) -----------------------------------------------------------------------

export type ImportStatus = z.infer<typeof importStatusSchema>
export type ImportIssue = z.infer<typeof importIssueSchema>
export type ImportProduction = z.infer<typeof importProductionSchema>
export type ImportDish = z.infer<typeof importDishSchema>
export type ImportRecipe = ImportProduction | ImportDish
export type RecipeImportPreview = z.infer<typeof importPreviewSchema>
export type RecipeImportResult = z.infer<typeof importResultSchema>

// --- dish with several portions (Tech-spec 30) ---------------------------------------------------

/** divide: the quantities are of N dishes; keep: they already are of 1 dish. */
export type SingleDishMode = 'divide' | 'keep'
export type SingleDishPreview = z.infer<typeof singleDishPreviewSchema>

/** Body of both routes of /recipes/recipes/{id}/single-dish. */
export interface SingleDishBody {
  mode: SingleDishMode
  /** What the person saw on the screen. */
  portions: number
  merge_other_fees: boolean
}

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
  /** Recipe of a saved preparation; null for a bought item and for a line just added (the preview tells it). */
  subRecipeId: string | null
  isActive: boolean
  unit: Unit
  gross: string | null
  net: string | null
  factor: string | null
  lastEdited: LastEdited
}

/** A line of the composition as the preview, or the saved recipe, answers it. */
export interface LineCost {
  cost: string | null
  missingCost: boolean
  subRecipeId: string | null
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
  // sub-recipe (Tech-spec 08)
  /** Unit of control of the semi-prepared item; creation only (decision 9). */
  controlUnit: ControlUnit | null
  lossesCost: string | null
  /** Stock of the semi-prepared item, in the unit of control; creation only (decision 8). */
  initialStock: string | null
  minStock: string | null
  maxStock: string | null
  /** Sub-recipe only, by position: the first is the default at completion (Tech-spec 11). */
  shelfLives: ShelfLifeLineValues[]
}

/** Units of control of a sub-recipe (Tech-spec 03 §4.1). */
export type ControlUnit = 'kg' | 'l' | 'un'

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

/** Body of POST /recipes/recipes for a sub-recipe (Tech-spec 03 §4.1). */
export interface SubRecipePayload {
  recipe_type: 'sub_recipe'
  name: string
  category_id: string
  control_unit: ControlUnit
  yield_quantity: string
  portions: number
  prep_time_minutes: number | null
  description: string | null
  items: RecipeLinePayload[]
  steps: string[]
  labor_cost: string
  losses_cost: string
  min_stock: string
  max_stock: string
  initial_stock: string
  shelf_lives: ShelfLifeLinePayload[]
}

export type RecipePayload = FinalDishPayload | SubRecipePayload

/** Body of PATCH /recipes/recipes/{id}: only what changed; never the type, the unit of control
 * nor the stock (Tech-spec 03 §4.6). */
export type RecipePatch = Partial<Omit<FinalDishPayload, 'recipe_type'>> & {
  /** Sub-recipe only: a dish is always 1 dish (Tech-spec 13). */
  yield_quantity?: string
  losses_cost?: string
  /** The whole list when any line changed (Tech-spec 10 D2). */
  shelf_lives?: ShelfLifeLinePayload[]
}

/** Body of POST /recipes/recipes/costing: everything optional but the type (Tech-spec 03 D1). */
export interface CostingPayload {
  recipe_type: RecipeType
  items: { inventory_item_id: string; unit: Unit; gross_quantity: string }[]
  portions?: number
  yield_quantity?: string
  control_unit?: ControlUnit
  losses_cost?: string
  labor_cost?: string
  additional_costs?: string
  other_fees?: string
  markup?: string
  menu_price?: string
}
