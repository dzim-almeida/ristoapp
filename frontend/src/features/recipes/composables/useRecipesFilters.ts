import { refDebounced } from '@vueuse/core'
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { RECIPE_SEARCH_MAX, SEARCH_DEBOUNCE_MS } from '../constants'
import { readRecipesQuery, toRecipesQuery } from '../schemas/filters.schema'
import type { HealthFilter, RecipesFilters, RecipeType } from '../types'
import { useRecipesApi } from './useRecipesApi'

/**
 * Filters of the recipe list, kept in the URL (Tech-spec 06 §8, as useInventoryFilters).
 * Always router.replace: typing a search must not fill the history.
 */
export function useRecipesFilters() {
  const route = useRoute()
  const router = useRouter()
  // The tab is the type; only the shared device lists every type (Tech-spec 21 D1, D7)
  const { device } = useRecipesApi()

  const filters = computed<RecipesFilters>(() => readRecipesQuery(route.query, { device }))

  // The field updates on every key; only the URL waits for the pause
  const searchText = ref(filters.value.search)
  const debouncedSearch = refDebounced(searchText, SEARCH_DEBOUNCE_MS)

  async function write(next: RecipesFilters): Promise<void> {
    await router.replace({ query: toRecipesQuery(next, { device }) })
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
      // The tab is not a filter of the bar (as the kind of the stock); on the device the type select is
      return Boolean(search || categoryId || (device && type) || status || health)
    }),
    applySearch,
    setCategory: (categoryId: string | null) => write({ ...filters.value, categoryId, page: 1 }),
    /** Another tab: the category belongs to a group and the health only exists in Pratos (D2). */
    setType: (type: RecipeType | null) => write({ ...filters.value, type, categoryId: null, health: null, page: 1 }),
    setStatus: (status: RecipesFilters['status']) => write({ ...filters.value, status, page: 1 }),
    setHealth: (health: HealthFilter | null) => write({ ...filters.value, health, page: 1 }),
    setPage: (page: number) => write({ ...filters.value, page }),
    clear: async () => {
      searchText.value = ''
      // The tab stays: it is the view, not a filter (Tech-spec 21 §14 case 6); the device type select is a filter
      await write({
        search: '',
        categoryId: null,
        type: device ? null : filters.value.type,
        status: null,
        health: null,
        page: 1,
      })
    },
  }
}
