import { http } from '@/shared/api/client'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'

import { RECIPE_CATEGORIES_PAGE_SIZE } from './constants'
import {
  recipeCategoryOptionSchema,
  recipeCategorySchema,
  suggestedRecipeCategoriesSchema,
} from './schemas/category.schema'
import type {
  Paginated,
  RecipeCategory,
  RecipeCategoryFilters,
  RecipeCategoryOption,
  SuggestedRecipeCategories,
} from './types'

const categoryEnvelope = successEnvelope(recipeCategorySchema)
const categoryListEnvelope = paginatedEnvelope(recipeCategorySchema)
const categoryOptionsEnvelope = successEnvelope(recipeCategoryOptionSchema.array())
const suggestedEnvelope = successEnvelope(suggestedRecipeCategoriesSchema)

// The id is a validated UUID; encoded anyway, by habit
const categoryUrl = (categoryId: string) => `/recipes/categories/${encodeURIComponent(categoryId)}`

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
}
