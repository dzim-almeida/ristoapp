import { deviceHttp } from '@/shared/api/device'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'

import { recipeCategoryOptionSchema } from '../schemas/category.schema'
import { recipeListItemSchema } from '../schemas/recipe-list.schema'
import { recipeSchema } from '../schemas/recipe.schema'
import { toListParams } from '../service'
import type { Paginated, Recipe, RecipeCategoryOption, RecipeListItem, RecipesFilters } from '../types'

const listEnvelope = paginatedEnvelope(recipeListItemSchema)
const recipeEnvelope = successEnvelope(recipeSchema)
const optionsEnvelope = successEnvelope(recipeCategoryOptionSchema.array())

/**
 * The recipe reads of the shared device (Tech-spec 16), through the device client: the routes of
 * Operational 03, with the cook profile. The same answers as the app, read only.
 */
export const deviceRecipesService = {
  async listRecipes(filters: RecipesFilters): Promise<Paginated<RecipeListItem>> {
    const { data } = await deviceHttp.get<unknown>('/recipes/recipes', { params: toListParams(filters) })
    const parsed = listEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  async getRecipe(recipeId: string): Promise<Recipe> {
    const { data } = await deviceHttp.get<unknown>(`/recipes/recipes/${encodeURIComponent(recipeId)}`)
    return recipeEnvelope.parse(data).data
  },

  async listCategoryOptions(): Promise<RecipeCategoryOption[]> {
    const { data } = await deviceHttp.get<unknown>('/recipes/categories/options')
    return optionsEnvelope.parse(data).data
  },
}
