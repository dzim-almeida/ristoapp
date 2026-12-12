import { refDebounced } from '@vueuse/core'
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { SEARCH_DEBOUNCE_MS, SEARCH_MAX } from '../constants'
import { readInventoryQuery, toInventoryQuery } from '../schemas/filters.schema'
import type { InventoryFilters, ItemKind, ItemStatusFilter, ResaleFilter, StockLevelFilter } from '../types'

// Every status by default (revision 3): "Ativos" and "Inativos" are the filters
const DEFAULTS: Omit<InventoryFilters, 'kind'> = { search: '', categoryId: null, groupIds: [], status: 'all', level: null, resale: null, page: 1 }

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
      const { search, categoryId, groupIds, status, level, resale } = filters.value
      return Boolean(search || categoryId || groupIds.length > 0 || level || resale || status !== 'all')
    }),
    setSearch: (text: string) => {
      searchText.value = text
    },
    applySearch,
    // The category that no longer fits the groups is cleared by the view, once the options are known (D10)
    setGroups: (groupIds: string[]) => write({ ...filters.value, groupIds, page: 1 }),
    setCategory: (categoryId: string | null) => write({ ...filters.value, categoryId, page: 1 }),
    setStatus: (status: ItemStatusFilter) => write({ ...filters.value, status, page: 1 }),
    setLevel: (level: StockLevelFilter | null) => write({ ...filters.value, level, page: 1 }),
    setResale: (resale: ResaleFilter | null) => write({ ...filters.value, resale, page: 1 }),
    // The categories change with the kind (review R2): the chosen one does not follow. A
    // semi-prepared item is never resale: the filter goes away there (Inventory 25), and it is
    // always in the system group, so no group filter either; they do not come back (Inventory 49 D4)
    setKind: (kind: ItemKind | null) =>
      write({
        ...filters.value,
        kind,
        categoryId: null,
        groupIds: kind === 'semi_prepared' ? [] : filters.value.groupIds,
        resale: kind === 'semi_prepared' ? null : filters.value.resale,
        page: 1,
      }),
    setPage: (page: number) => write({ ...filters.value, page }),
    clear: async () => {
      searchText.value = ''
      // The kind stays: it is the chosen view, like a tab (Inventory 13 D2)
      await write({ ...DEFAULTS, kind: filters.value.kind })
    },
  }
}
