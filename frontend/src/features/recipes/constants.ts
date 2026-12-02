import type { ConservationModeFilters, ControlUnit, RecipeCategoryFilters, RecipesFilters, Unit } from './types'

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
  summary: ['recipes', 'summary'] as const,
  usages: (recipeId: string) => ['recipes', 'usages', recipeId] as const,
  recipe: (recipeId: string) => ['recipes', 'recipe', recipeId] as const,
  // Tech-spec 18: the default markup of a new recipe, from the restaurant parameters
  defaults: ['recipes', 'defaults'] as const,
  servingContainers: ['recipes', 'serving-containers'] as const,
  itemSearch: (search: string) => ['recipes', 'item-search', search] as const,
  // Tech-spec 11 §8: under 'recipes', reloaded with the rest after a write
  conservationModes: (filters: ConservationModeFilters) => ['recipes', 'conservation-modes', filters] as const,
  conservationModeOptions: ['recipes', 'conservation-mode-options'] as const,
}

export const CONSERVATION_MODES_PAGE_SIZE = 20

export const CONSERVATION_MODE_GONE_NOTICE = 'Este modo de conservação não existe mais. A lista foi atualizada.'

/** Pause after the last change before the costs are asked again (Tech-spec 07 §8.2). */
export const COSTING_DEBOUNCE_MS = 300
/** From 2 letters on, as the movement modal. */
export const ITEM_SEARCH_MIN = 2

export const RECIPE_CATEGORY_GONE_NOTICE = 'Esta categoria não existe mais. A lista foi atualizada.'

export const RECIPE_GONE_NOTICE = 'Esta ficha técnica não existe mais. A lista foi atualizada.'

/** Units as shown on screen: liters with a capital L (as the inventory, decision 9). */
export const UNIT_LABELS: Record<Unit, string> = { kg: 'kg', g: 'g', l: 'L', ml: 'ml', un: 'un' }

/** Units of control of a sub-recipe, as the Figma (401:2334). */
export const CONTROL_UNIT_LABELS: Record<ControlUnit, string> = { kg: 'Quilograma (KG)', l: 'Litro (L)', un: 'Unidade (UN)' }
/** Suffix of the quantities in the unit of control: "KG", "L", "UN". */
export const CONTROL_UNIT_SUFFIXES: Record<ControlUnit, string> = { kg: 'KG', l: 'L', un: 'UN' }

/** Link to the semi-prepared item, written as text: features do not import each other. */
export const INVENTORY_ITEM_ROUTE_NAME = 'estoque-insumo'
