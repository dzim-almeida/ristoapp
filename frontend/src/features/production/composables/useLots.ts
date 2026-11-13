// The lots page (Production 08 §9.2): the list with its URL filters, the summary cards and the
// inventory categories of the filter.
import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { refDebounced } from '@vueuse/core'
import { computed, ref, watch, type Ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { LOT_SEARCH_MAX, lotKeys, productionKeys, SEARCH_DEBOUNCE_MS } from '../constants'
import { readLotsQuery, toLotsQuery } from '../schemas/lots-filters.schema'
import type { LotsFilters, LotStatus } from '../types'
import { useProductionApi } from './useProductionApi'

export function useLots(filters: Ref<LotsFilters>) {
  const { api, key } = useProductionApi()
  return useQuery({
    queryKey: computed(() => key(lotKeys.list(filters.value))),
    queryFn: () => api.listLots(filters.value),
    placeholderData: keepPreviousData,
  })
}

/** Cards of the lots page and the alerts of the overview. */
export function useLotsSummary() {
  const { api, key } = useProductionApi()
  return useQuery({ queryKey: key(lotKeys.summary), queryFn: () => api.getLotsSummary() })
}

export function useItemCategoryOptions() {
  const { api, key } = useProductionApi()
  return useQuery({
    queryKey: key(productionKeys.itemCategoryOptions),
    queryFn: () => api.listItemCategoryOptions(),
    staleTime: 60_000,
  })
}

/** Filters of the lot list, kept in the URL (as useOrdersFilters). Always router.replace. */
export function useLotsFilters() {
  const route = useRoute()
  const router = useRouter()

  const filters = computed<LotsFilters>(() => readLotsQuery(route.query))
  const searchText = ref(filters.value.search)
  const debouncedSearch = refDebounced(searchText, SEARCH_DEBOUNCE_MS)

  async function write(next: LotsFilters): Promise<void> {
    await router.replace({ query: toLotsQuery(next) })
  }

  async function applySearch(): Promise<void> {
    const search = searchText.value.trim().slice(0, LOT_SEARCH_MAX)
    if (search === filters.value.search) return
    await write({ ...filters.value, search, page: 1 })
  }

  watch(debouncedSearch, () => void applySearch())
  watch(
    () => filters.value.search,
    (search) => {
      if (search !== searchText.value.trim()) searchText.value = search
    },
  )

  return {
    filters,
    searchText,
    hasActiveFilters: computed(() => Boolean(filters.value.search || filters.value.status || filters.value.categoryId)),
    applySearch,
    setStatus: (status: LotStatus | null) => write({ ...filters.value, status, page: 1 }),
    setCategory: (categoryId: string | null) => write({ ...filters.value, categoryId, page: 1 }),
    setPage: (page: number) => write({ ...filters.value, page }),
    clear: async () => {
      searchText.value = ''
      await write({ search: '', status: null, categoryId: null, page: 1 })
    },
  }
}
