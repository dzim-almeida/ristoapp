import type { ConservationModeFilters, ControlUnit, RecipeCategoryFilters, RecipeGroup, RecipesFilters, RecipeType, Unit } from './types'

/** Pause after the last key before the search reaches the URL (as Inventory 06). */
export const SEARCH_DEBOUNCE_MS = 300

/** How long the success notice stays (as Team 04 §10.3). */
export const NOTICE_MS = 6000

export const RECIPE_CATEGORIES_PAGE_SIZE = 20
export const RECIPES_PAGE_SIZE = 20

/** The API accepts searches of up to 120 characters (Tech-spec 04 §4.1). */
export const RECIPE_SEARCH_MAX = 120

/** Category options change little and serve the filters and the recipe form. */
export const CATEGORY_OPTIONS_STALE_MS = 60_000

// Every key starts with 'recipes': invalidating it after a write reloads the dashboard, the
// recipe and the categories (D3)
export const recipeKeys = {
  all: ['recipes'] as const,
  categories: (filters: RecipeCategoryFilters) => ['recipes', 'categories', filters] as const,
  categoryOptions: ['recipes', 'category-options'] as const,
  list: (filters: RecipesFilters) => ['recipes', 'list', filters] as const,
  summary: (type: RecipeType) => ['recipes', 'summary', type] as const,
  // Categories linked to a group, for "N de 15" (Tech-spec 21 §6.2)
  groupCounts: ['recipes', 'group-counts'] as const,
  linkable: (group: RecipeGroup, search: string) => ['recipes', 'linkable-categories', group, search] as const,
  usages: (recipeId: string) => ['recipes', 'usages', recipeId] as const,
  recipe: (recipeId: string) => ['recipes', 'recipe', recipeId] as const,
  historyOf: (recipeId: string) => ['recipes', 'history', recipeId] as const,
  history: (recipeId: string, page: number) => ['recipes', 'history', recipeId, page] as const,
  servingContainers: ['recipes', 'serving-containers'] as const,
  itemSearch: (search: string) => ['recipes', 'item-search', search] as const,
  // Tech-spec 11 §8: under 'recipes', reloaded with the rest after a write
  conservationModes: (filters: ConservationModeFilters) => ['recipes', 'conservation-modes', filters] as const,
  conservationModeOptions: ['recipes', 'conservation-mode-options'] as const,
}

/** The tab names of the two fixed groups of recipe categories (Tech-spec 21 §6.3). */
export const RECIPE_GROUP_LABELS: Record<RecipeGroup, string> = { dish: 'Pratos', production: 'Preparos' }

/** Texts that change with the type: its name, the total card and what the table footer counts. */
export const RECIPE_TYPE_LABELS: Record<RecipeType, { name: string; total: string; nouns: [one: string, many: string] }> = {
  final_dish: { name: 'Prato', total: 'Total de pratos', nouns: ['prato', 'pratos'] },
  sub_recipe: { name: 'Preparo', total: 'Total de preparos', nouns: ['preparo', 'preparos'] },
}

export const CONSERVATION_MODES_PAGE_SIZE = 20

export const CONSERVATION_MODE_GONE_NOTICE = 'Este modo de conservação não existe mais. A lista foi atualizada.'

/** Pause after the last change before the costs are asked again (Tech-spec 07 §8.2). */
export const COSTING_DEBOUNCE_MS = 300
/** From 2 letters on, as the movement modal. */
export const ITEM_SEARCH_MIN = 2

export const RECIPE_CATEGORY_GONE_NOTICE = 'Esta categoria não existe mais. A lista foi atualizada.'

export const RECIPE_GONE_NOTICE = 'Esta ficha técnica não existe mais. A lista foi atualizada.'

export const RECIPE_DELETED_NOTICE = 'Ficha excluída.'

export const HISTORY_PAGE_SIZE = 10
/** Day the history went live: what changed before it was not recorded (Tech-spec 38 §6.3). */
export const HISTORY_STARTED_ON = '30/12/2026'

/** Units as shown on screen: liters with a capital L (as the inventory, decision 9). */
export const UNIT_LABELS: Record<Unit, string> = { kg: 'kg', g: 'g', l: 'L', ml: 'ml', un: 'un' }

/** Units of control of a sub-recipe (Figma 401:2334), with the spelling of UNIT_LABELS (Tech-spec 37 §6.4). */
export const CONTROL_UNIT_LABELS: Record<ControlUnit, string> = { kg: 'Quilograma (kg)', l: 'Litro (L)', un: 'Unidade (un)' }

/** Link to the semi-prepared item, written as text: features do not import each other. */
export const INVENTORY_ITEM_ROUTE_NAME = 'estoque-insumo'
/** "Novo Insumo" of the stock, opened by the import (Tech-spec 29). */
export const ADD_ITEM_ROUTE_NAME = 'estoque-insumo-novo'
export const INVENTORY_OVERVIEW_ROUTE_NAME = 'estoque-visao-geral'

/** Limits of the import (import decision 33), checked before sending. */
export const IMPORT_MAX_BYTES = 5 * 1024 * 1024
export const IMPORT_PAGE_SIZE = 20
/** Long lists of the import show this many entries and "Ver todos". */
export const IMPORT_LIST_LIMIT = 10
