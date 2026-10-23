import type { z } from 'zod'

import type {
  recipeCategoryFormSchema,
  recipeCategoryOptionSchema,
  recipeCategorySchema,
  suggestedRecipeCategoriesSchema,
} from './schemas/category.schema'
import type { healthSchema, recipeTypeSchema, unitSchema } from './schemas/common.schema'
import type { recipeListItemSchema, recipesSummarySchema, recipeUsagesSchema } from './schemas/recipe-list.schema'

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
