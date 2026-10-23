import { http } from '@/shared/api/client'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'

import { RECIPE_CATEGORIES_PAGE_SIZE, RECIPES_PAGE_SIZE } from './constants'
import {
  recipeCategoryOptionSchema,
  recipeCategorySchema,
  suggestedRecipeCategoriesSchema,
} from './schemas/category.schema'
import { recipeListItemSchema, recipesSummarySchema, recipeUsagesSchema } from './schemas/recipe-list.schema'
import type {
  Paginated,
  RecipeCategory,
  RecipeCategoryFilters,
  RecipeCategoryOption,
  RecipeListItem,
  RecipesFilters,
  RecipesSummary,
  RecipeUsages,
  SuggestedRecipeCategories,
} from './types'

const categoryEnvelope = successEnvelope(recipeCategorySchema)
const categoryListEnvelope = paginatedEnvelope(recipeCategorySchema)
const categoryOptionsEnvelope = successEnvelope(recipeCategoryOptionSchema.array())
const suggestedEnvelope = successEnvelope(suggestedRecipeCategoriesSchema)
const recipeListEnvelope = paginatedEnvelope(recipeListItemSchema)
const summaryEnvelope = successEnvelope(recipesSummarySchema)
const usagesEnvelope = successEnvelope(recipeUsagesSchema)

// The id is a validated UUID; encoded anyway, by habit
const categoryUrl = (categoryId: string) => `/recipes/categories/${encodeURIComponent(categoryId)}`
export const recipeUrl = (recipeId: string) => `/recipes/recipes/${encodeURIComponent(recipeId)}`

/** Only the filled filters go to the API; without a status it lists active and inactive. */
export function toListParams(filters: RecipesFilters): Record<string, string | number> {
  const params: Record<string, string | number> = { page: filters.page, page_size: RECIPES_PAGE_SIZE }
  const search = filters.search.trim()
  if (search) params.search = search
  if (filters.categoryId) params.category_id = filters.categoryId
  if (filters.type) params.recipe_type = filters.type
  if (filters.status) params.status = filters.status
  if (filters.health) params.health = filters.health
  return params
}

function toCategoryParams(filters: RecipeCategoryFilters): Record<string, string | number> {
  const params: Record<string, string | number> = { page: filters.page, page_size: RECIPE_CATEGORIES_PAGE_SIZE }
  const search = filters.search.trim()
  if (search) params.search = search
  if (filters.status) params.status = filters.status
  return params
}

export const recipesService = {
  // --- categories (Tech-spec 05) -----------------------------------------------------------

  async listCategories(filters: RecipeCategoryFilters): Promise<Paginated<RecipeCategory>> {
    const { data } = await http.get<unknown>('/recipes/categories', { params: toCategoryParams(filters) })
    const parsed = categoryListEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  async listCategoryOptions(): Promise<RecipeCategoryOption[]> {
    const { data } = await http.get<unknown>('/recipes/categories/options')
    return categoryOptionsEnvelope.parse(data).data
  },

  async createCategory(name: string): Promise<RecipeCategory> {
    const { data } = await http.post<unknown>('/recipes/categories', { name })
    return categoryEnvelope.parse(data).data
  },

  async createSuggestedCategories(): Promise<SuggestedRecipeCategories> {
    const { data } = await http.post<unknown>('/recipes/categories/suggested')
    return suggestedEnvelope.parse(data).data
  },

  async renameCategory(categoryId: string, name: string): Promise<RecipeCategory> {
    const { data } = await http.patch<unknown>(categoryUrl(categoryId), { name })
    return categoryEnvelope.parse(data).data
  },

  async setCategoryStatus(categoryId: string, isActive: boolean): Promise<RecipeCategory> {
    const { data } = await http.patch<unknown>(`${categoryUrl(categoryId)}/status`, { is_active: isActive })
    return categoryEnvelope.parse(data).data
  },

  async deleteCategory(categoryId: string): Promise<void> {
    // 204 without body: nothing to validate
    await http.delete(categoryUrl(categoryId))
  },

  // --- dashboard (Tech-spec 06) --------------------------------------------------------------

  async listRecipes(filters: RecipesFilters): Promise<Paginated<RecipeListItem>> {
    const { data } = await http.get<unknown>('/recipes/recipes', { params: toListParams(filters) })
    const parsed = recipeListEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  async getSummary(): Promise<RecipesSummary> {
    const { data } = await http.get<unknown>('/recipes/recipes/summary')
    return summaryEnvelope.parse(data).data
  },

  async getUsages(recipeId: string): Promise<RecipeUsages> {
    const { data } = await http.get<unknown>(`${recipeUrl(recipeId)}/usages`)
    return usagesEnvelope.parse(data).data
  },

  /** The answer (the whole recipe) is not needed by the dashboard: the list reloads. */
  async setRecipeStatus(recipeId: string, isActive: boolean): Promise<void> {
    await http.patch<unknown>(`${recipeUrl(recipeId)}/status`, { is_active: isActive })
  },
}
