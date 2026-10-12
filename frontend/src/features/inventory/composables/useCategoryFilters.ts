import { refDebounced } from '@vueuse/core'
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { SEARCH_DEBOUNCE_MS } from '../constants'
import { readCategoryQuery, toCategoryQuery } from '../schemas/category-filters.schema'
import { CATEGORY_NAME_MAX } from '../schemas/category.schema'
import type { CategoryFilters } from '../types'

/** Filters of the category list, kept in the URL (Inventory 06 §8.3, as useInventoryFilters). */
export function useCategoryFilters() {
  const route = useRoute()
  const router = useRouter()

  const filters = computed<CategoryFilters>(() => readCategoryQuery(route.query))

  const searchText = ref(filters.value.search)
  const debouncedSearch = refDebounced(searchText, SEARCH_DEBOUNCE_MS)

  async function write(next: CategoryFilters): Promise<void> {
    await router.replace({ query: toCategoryQuery(next) })
  }

  async function applySearch(): Promise<void> {
    const search = searchText.value.trim().slice(0, CATEGORY_NAME_MAX)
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
    setStatus: (status: CategoryFilters['status']) => write({ ...filters.value, status, page: 1 }),
    setPage: (page: number) => write({ ...filters.value, page }),
    clear: async () => {
      searchText.value = ''
      await write({ search: '', status: null, page: 1 })
    },
  }
}
