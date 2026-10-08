import { refDebounced } from '@vueuse/core'
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { SEARCH_DEBOUNCE_MS, SEARCH_MAX } from '../constants'
import { readInventoryQuery, toInventoryQuery } from '../schemas/filters.schema'
import type { InventoryFilters, ItemStatusFilter, StockLevelFilter } from '../types'

const DEFAULTS: InventoryFilters = { search: '', categoryId: null, status: 'active', level: null, page: 1 }

/**
 * Filters of the item list, kept in the URL (Inventory 05 §8.3, as useTeamFilters). Always
 * router.replace: typing a search must not fill the history.
 */
export function useInventoryFilters() {
  const route = useRoute()
  const router = useRouter()

  const filters = computed<InventoryFilters>(() => readInventoryQuery(route.query))

  // The field updates on every key; only the URL waits for the pause
  const searchText = ref(filters.value.search)
  const debouncedSearch = refDebounced(searchText, SEARCH_DEBOUNCE_MS)

  async function write(next: InventoryFilters): Promise<void> {
    await router.replace({ query: toInventoryQuery(next) })
  }

  async function applySearch(): Promise<void> {
    const search = searchText.value.trim().slice(0, SEARCH_MAX)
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
      const { search, categoryId, status, level } = filters.value
      return Boolean(search || categoryId || level || status !== 'active')
    }),
    setSearch: (text: string) => {
      searchText.value = text
    },
    applySearch,
    setCategory: (categoryId: string | null) => write({ ...filters.value, categoryId, page: 1 }),
    setStatus: (status: ItemStatusFilter) => write({ ...filters.value, status, page: 1 }),
    setLevel: (level: StockLevelFilter | null) => write({ ...filters.value, level, page: 1 }),
    setPage: (page: number) => write({ ...filters.value, page }),
    /**
     * The "Abaixo do mínimo" card (decision 21): on, it also shows active items only, the
     * ones its number counts (D4); off, it clears the level.
     */
    toggleBelowMinimum: () =>
      filters.value.level === 'below_minimum'
        ? write({ ...filters.value, level: null, page: 1 })
        : write({ ...filters.value, level: 'below_minimum', status: 'active', page: 1 }),
    clear: async () => {
      searchText.value = ''
      await write(DEFAULTS)
    },
  }
}
