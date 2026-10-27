import { refDebounced } from '@vueuse/core'
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { RECIPE_SEARCH_MAX, SEARCH_DEBOUNCE_MS } from '../constants'
import { readRecipesQuery, toRecipesQuery } from '../schemas/filters.schema'
import type { Health, RecipesFilters, RecipeType } from '../types'

const DEFAULTS: RecipesFilters = { search: '', categoryId: null, type: null, status: null, health: null, page: 1 }

/**
 * Filters of the recipe list, kept in the URL (Tech-spec 06 §8, as useInventoryFilters).
 * Always router.replace: typing a search must not fill the history.
 */
export function useRecipesFilters() {
  const route = useRoute()
  const router = useRouter()

  const filters = computed<RecipesFilters>(() => readRecipesQuery(route.query))

  // The field updates on every key; only the URL waits for the pause
  const searchText = ref(filters.value.search)
  const debouncedSearch = refDebounced(searchText, SEARCH_DEBOUNCE_MS)

  async function write(next: RecipesFilters): Promise<void> {
    await router.replace({ query: toRecipesQuery(next) })
  }

  async function applySearch(): Promise<void> {
    const search = searchText.value.trim().slice(0, RECIPE_SEARCH_MAX)
    if (search === filters.value.search) return
    await write({ ...filters.value, search, page: 1 })
  }

  watch(debouncedSearch, () => void applySearch())

  // Back/forward: the field follows the URL
  watch(
    () => filters.value.search,
    (search) => {
      if (search !== searchText.value.trim()) searchText.value = search
    },
  )

  return {
    filters,
    searchText,
    hasActiveFilters: computed(() => {
      const { search, categoryId, type, status, health } = filters.value
      return Boolean(search || categoryId || type || status || health)
    }),
    applySearch,
    setCategory: (categoryId: string | null) => write({ ...filters.value, categoryId, page: 1 }),
    setType: (type: RecipeType | null) => write({ ...filters.value, type, page: 1 }),
    setStatus: (status: RecipesFilters['status']) => write({ ...filters.value, status, page: 1 }),
    setHealth: (health: Health | null) => write({ ...filters.value, health, page: 1 }),
    setPage: (page: number) => write({ ...filters.value, page }),
    clear: async () => {
      searchText.value = ''
      await write(DEFAULTS)
    },
  }
}
