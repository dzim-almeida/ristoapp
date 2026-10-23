import type { RecipeCategoryFilters } from './types'

/** Pause after the last key before the search reaches the URL (as Inventory 06). */
export const SEARCH_DEBOUNCE_MS = 300

/** How long the success notice stays (as Team 04 §10.3). */
export const NOTICE_MS = 6000

export const RECIPE_CATEGORIES_PAGE_SIZE = 20

/** Category options change little and serve the filters and the recipe form. */
export const CATEGORY_OPTIONS_STALE_MS = 60_000

// Every key starts with 'recipes': invalidating it after a write reloads the dashboard, the
// recipe and the categories (D3)
export const recipeKeys = {
  all: ['recipes'] as const,
  categories: (filters: RecipeCategoryFilters) => ['recipes', 'categories', filters] as const,
  categoryOptions: ['recipes', 'category-options'] as const,
}

export const RECIPE_CATEGORY_GONE_NOTICE = 'Esta categoria não existe mais. A lista foi atualizada.'
