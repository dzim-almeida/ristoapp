import type { z } from 'zod'

import type {
  recipeCategoryFormSchema,
  recipeCategoryOptionSchema,
  recipeCategorySchema,
  suggestedRecipeCategoriesSchema,
} from './schemas/category.schema'
import type { healthSchema, recipeTypeSchema, unitSchema } from './schemas/common.schema'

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
