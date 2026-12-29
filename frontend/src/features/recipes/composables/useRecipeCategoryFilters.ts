import { refDebounced } from '@vueuse/core'
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { SEARCH_DEBOUNCE_MS } from '../constants'
import { readRecipeCategoryQuery, toRecipeCategoryQuery } from '../schemas/category-filters.schema'
import { RECIPE_CATEGORY_NAME_MAX } from '../schemas/category.schema'
import type { RecipeCategoryFilters, RecipeGroup } from '../types'

/** Filters of the category list, kept in the URL (Tech-spec 05 §8.2, as Inventory 06). */
export function useRecipeCategoryFilters() {
  const route = useRoute()
  const router = useRouter()

  const filters = computed<RecipeCategoryFilters>(() => readRecipeCategoryQuery(route.query))

  const searchText = ref(filters.value.search)
  const debouncedSearch = refDebounced(searchText, SEARCH_DEBOUNCE_MS)

  // Always replace: typing a search must not fill the history
  async function write(next: RecipeCategoryFilters): Promise<void> {
    await router.replace({ query: toRecipeCategoryQuery(next) })
  }

  async function applySearch(): Promise<void> {
    const search = searchText.value.trim().slice(0, RECIPE_CATEGORY_NAME_MAX)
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
    hasActiveFilters: computed(() => Boolean(filters.value.search || filters.value.status)),
    applySearch,
    /** Another tab: its own list, from page 1; search and status stay (they hold inside a tab). */
    setGroup: (group: RecipeGroup) => write({ ...filters.value, group, page: 1 }),
    setStatus: (status: RecipeCategoryFilters['status']) => write({ ...filters.value, status, page: 1 }),
    setPage: (page: number) => write({ ...filters.value, page }),
    clear: async () => {
      searchText.value = ''
      await write({ group: filters.value.group, search: '', status: null, page: 1 })
    },
  }
}
