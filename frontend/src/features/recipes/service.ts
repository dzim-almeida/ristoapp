import { z } from 'zod'

import { http } from '@/shared/api/client'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'

import { CONSERVATION_MODES_PAGE_SIZE, HISTORY_PAGE_SIZE, RECIPE_CATEGORIES_PAGE_SIZE, RECIPES_PAGE_SIZE } from './constants'
import {
  recipeCategoryOptionSchema,
  recipeCategorySchema,
  suggestedRecipeCategoriesSchema,
} from './schemas/category.schema'
import {
  conservationModeOptionSchema,
  conservationModeSchema,
  suggestedConservationModesSchema,
  type ConservationModeBody,
} from './schemas/conservation-mode.schema'
import { recipeHistoryEntrySchema } from './schemas/recipe-history.schema'
import { recipeListItemSchema, recipesSummarySchema, recipeUsagesSchema } from './schemas/recipe-list.schema'
import { itemOptionSchema, recipeCostingSchema, recipeSchema } from './schemas/recipe.schema'
import { singleDishPreviewSchema } from './schemas/single-dish.schema'
import type {
  ConservationMode,
  ConservationModeFilters,
  ConservationModeOption,
  CostingPayload,
  RecipePayload,
  ItemOption,
  Paginated,
  Recipe,
  RecipeCosting,
  RecipeCategory,
  RecipeCategoryFilters,
  RecipeCategoryOption,
  RecipeGroup,
  RecipeHistoryEntry,
  RecipeListItem,
  RecipePatch,
  RecipesFilters,
  RecipesSummary,
  RecipeType,
  RecipeUsages,
  SingleDishBody,
  SingleDishPreview,
  SuggestedConservationModes,
  SuggestedRecipeCategories,
} from './types'

const categoryEnvelope = successEnvelope(recipeCategorySchema)
const categoryListEnvelope = paginatedEnvelope(recipeCategorySchema)
const historyEnvelope = paginatedEnvelope(recipeHistoryEntrySchema)
const categoryOptionsEnvelope = successEnvelope(recipeCategoryOptionSchema.array())
const suggestedEnvelope = successEnvelope(suggestedRecipeCategoriesSchema)
const recipeListEnvelope = paginatedEnvelope(recipeListItemSchema)
const summaryEnvelope = successEnvelope(recipesSummarySchema)
const usagesEnvelope = successEnvelope(recipeUsagesSchema)
const recipeEnvelope = successEnvelope(recipeSchema)
const singleDishEnvelope = successEnvelope(singleDishPreviewSchema)
const costingEnvelope = successEnvelope(recipeCostingSchema)
const containersEnvelope = successEnvelope(z.array(z.string()))
const itemOptionsEnvelope = paginatedEnvelope(itemOptionSchema)
const modeEnvelope = successEnvelope(conservationModeSchema)
const modeListEnvelope = paginatedEnvelope(conservationModeSchema)
const modeOptionsEnvelope = successEnvelope(conservationModeOptionSchema.array())
const suggestedModesEnvelope = successEnvelope(suggestedConservationModesSchema)

// Routes of the inventory module, called here: features do not import each other (D2)
const MODES_URL = '/inventory/conservation-modes'
const modeUrl = (modeId: string) => `${MODES_URL}/${encodeURIComponent(modeId)}`

/** Items offered for the composition (Tech-spec 07 §8.3): active only, up to 10. */
export const ITEM_SEARCH_PAGE_SIZE = 10

/** "Vincular existente" lists up to 100: refine by typing (as the stock ones). */
const LINKABLE_CATEGORIES_PAGE_SIZE = 100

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
  const params: Record<string, string | number> = {
    group: filters.group,
    page: filters.page,
    page_size: RECIPE_CATEGORIES_PAGE_SIZE,
  }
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

  /** Active categories; with a group, only those linked to it (Tech-spec 21 §6.1). */
  async listCategoryOptions(group?: RecipeGroup): Promise<RecipeCategoryOption[]> {
    const { data } = await http.get<unknown>('/recipes/categories/options', { params: group ? { group } : undefined })
    return categoryOptionsEnvelope.parse(data).data
  },

  /** Categories linked to a group: one item is enough, the total is in the meta ("N de 15"). */
  async countGroupCategories(group: RecipeGroup): Promise<number> {
    const { data } = await http.get<unknown>('/recipes/categories', { params: { group, page: 1, page_size: 1 } })
    return categoryListEnvelope.parse(data).meta.total_items
  },

  /** Active categories that are not in the group yet, for "Vincular existente" (up to 100). */
  async listLinkableCategories(group: RecipeGroup, search: string): Promise<RecipeCategory[]> {
    const params: Record<string, string | number> = { page: 1, page_size: LINKABLE_CATEGORIES_PAGE_SIZE, status: 'active' }
    if (search.trim()) params.search = search.trim()
    const { data } = await http.get<unknown>('/recipes/categories', { params })
    return categoryListEnvelope.parse(data).data.filter((category) => !category.groups.includes(group))
  },

  async createCategory(name: string, group: RecipeGroup): Promise<RecipeCategory> {
    const { data } = await http.post<unknown>('/recipes/categories', { name, group })
    return categoryEnvelope.parse(data).data
  },

  async linkCategoryGroup(categoryId: string, group: RecipeGroup): Promise<RecipeCategory> {
    const { data } = await http.post<unknown>(`${categoryUrl(categoryId)}/groups`, { group })
    return categoryEnvelope.parse(data).data
  },

  async unlinkCategoryGroup(categoryId: string, group: RecipeGroup): Promise<void> {
    // 204 without body: nothing to validate
    await http.delete(`${categoryUrl(categoryId)}/groups/${group}`)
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

  // --- conservation modes (Tech-spec 11) -----------------------------------------------------

  async listConservationModes(filters: ConservationModeFilters): Promise<Paginated<ConservationMode>> {
    const params: Record<string, string | number> = { page: filters.page, page_size: CONSERVATION_MODES_PAGE_SIZE }
    const search = filters.search.trim()
    if (search) params.search = search
    if (filters.status) params.status = filters.status
    const { data } = await http.get<unknown>(MODES_URL, { params })
    const parsed = modeListEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  /** Active modes, for the "Validade" block and the count of active ones. */
  async listConservationModeOptions(): Promise<ConservationModeOption[]> {
    const { data } = await http.get<unknown>(`${MODES_URL}/options`)
    return modeOptionsEnvelope.parse(data).data
  },

  async createConservationMode(body: ConservationModeBody): Promise<ConservationMode> {
    const { data } = await http.post<unknown>(MODES_URL, body)
    return modeEnvelope.parse(data).data
  },

  async updateConservationMode(modeId: string, body: ConservationModeBody): Promise<ConservationMode> {
    const { data } = await http.patch<unknown>(modeUrl(modeId), body)
    return modeEnvelope.parse(data).data
  },

  async setConservationModeStatus(modeId: string, isActive: boolean): Promise<ConservationMode> {
    const { data } = await http.patch<unknown>(`${modeUrl(modeId)}/status`, { is_active: isActive })
    return modeEnvelope.parse(data).data
  },

  async deleteConservationMode(modeId: string): Promise<void> {
    await http.delete(modeUrl(modeId))
  },

  async createSuggestedConservationModes(): Promise<SuggestedConservationModes> {
    const { data } = await http.post<unknown>(`${MODES_URL}/suggested`)
    return suggestedModesEnvelope.parse(data).data
  },

  // --- dashboard (Tech-spec 06) --------------------------------------------------------------

  async listRecipes(filters: RecipesFilters): Promise<Paginated<RecipeListItem>> {
    const { data } = await http.get<unknown>('/recipes/recipes', { params: toListParams(filters) })
    const parsed = recipeListEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  /** The cards of a tab and the counts of both (Tech-spec 20 §4.9). */
  async getSummary(type: RecipeType): Promise<RecipesSummary> {
    const { data } = await http.get<unknown>('/recipes/recipes/summary', { params: { recipe_type: type } })
    return summaryEnvelope.parse(data).data
  },

  async getUsages(recipeId: string): Promise<RecipeUsages> {
    const { data } = await http.get<unknown>(`${recipeUrl(recipeId)}/usages`)
    return usagesEnvelope.parse(data).data
  },

  async setRecipeStatus(recipeId: string, isActive: boolean): Promise<Recipe> {
    const { data } = await http.patch<unknown>(`${recipeUrl(recipeId)}/status`, { is_active: isActive })
    return recipeEnvelope.parse(data).data
  },

  // --- recipe form (Tech-spec 07) ------------------------------------------------------------

  /** Only a recipe nobody ever used; the others answer 409 with the reason (Tech-spec 33). */
  async deleteRecipe(recipeId: string): Promise<void> {
    await http.delete(recipeUrl(recipeId))
  },

  async getHistory(recipeId: string, page: number): Promise<Paginated<RecipeHistoryEntry>> {
    const { data } = await http.get<unknown>(`${recipeUrl(recipeId)}/history`, { params: { page, page_size: HISTORY_PAGE_SIZE } })
    const parsed = historyEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  async getRecipe(recipeId: string): Promise<Recipe> {
    const { data } = await http.get<unknown>(recipeUrl(recipeId))
    return recipeEnvelope.parse(data).data
  },

  async createRecipe(body: RecipePayload): Promise<Recipe> {
    const { data } = await http.post<unknown>('/recipes/recipes', body)
    return recipeEnvelope.parse(data).data
  },

  async updateRecipe(recipeId: string, body: RecipePatch): Promise<Recipe> {
    const { data } = await http.patch<unknown>(recipeUrl(recipeId), body)
    return recipeEnvelope.parse(data).data
  },

  /** How a dish of several portions becomes a recipe of one; writes nothing (Tech-spec 28). */
  async previewSingleDish(recipeId: string, body: SingleDishBody): Promise<SingleDishPreview> {
    const { data } = await http.post<unknown>(`${recipeUrl(recipeId)}/single-dish/preview`, body)
    return singleDishEnvelope.parse(data).data
  },

  async applySingleDish(recipeId: string, body: SingleDishBody): Promise<Recipe> {
    const { data } = await http.post<unknown>(`${recipeUrl(recipeId)}/single-dish`, body)
    return recipeEnvelope.parse(data).data
  },

  /** Costs while the user types (Tech-spec 03 D1); the signal cancels an older request. */
  async previewCosting(body: CostingPayload, signal?: AbortSignal): Promise<RecipeCosting> {
    const { data } = await http.post<unknown>('/recipes/recipes/costing', body, { signal })
    return costingEnvelope.parse(data).data
  },

  async listServingContainers(): Promise<string[]> {
    const { data } = await http.get<unknown>('/recipes/recipes/serving-containers')
    return containersEnvelope.parse(data).data
  },

  /** Route of the inventory module, called here: features do not import each other. */
  async searchItems(search: string, signal?: AbortSignal): Promise<ItemOption[]> {
    const { data } = await http.get<unknown>('/inventory/items', {
      params: { search, status: 'active', page: 1, page_size: ITEM_SEARCH_PAGE_SIZE },
      signal,
    })
    return itemOptionsEnvelope.parse(data).data
  },
}
