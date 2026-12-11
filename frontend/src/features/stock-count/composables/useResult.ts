import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { refDebounced } from '@vueuse/core'
import { computed, ref, watch, type Ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'

import { SEARCH_DEBOUNCE_MS, SEARCH_MAX, stockCountKeys } from '../constants'
import { readResultQuery, toResultQuery } from '../schemas/filters.schema'
import { stockCountService } from '../service'
import type { Divergence, ResultFilters } from '../types'

/** The filters of the result, kept in the URL (§8). A new filter goes back to page 1. */
export function useResultFilters() {
  const route = useRoute()
  const router = useRouter()
  const auth = useAuthStore()

  const filters = computed<ResultFilters>(() => readResultQuery(route.query, auth.hasRole('admin')))
  const searchText = ref(filters.value.search)
  const debouncedSearch = refDebounced(searchText, SEARCH_DEBOUNCE_MS)

  const write = (next: ResultFilters) => router.replace({ query: toResultQuery(next) })
  const setFilter = (change: Partial<ResultFilters>) => write({ ...filters.value, page: 1, ...change })

  watch(debouncedSearch, (text) => {
    const search = text.trim().slice(0, SEARCH_MAX)
    if (search !== filters.value.search) void setFilter({ search })
  })
  watch(
    () => filters.value.search,
    (search) => {
      if (search !== searchText.value.trim()) searchText.value = search
    },
  )

  return {
    filters,
    searchText,
    hasActiveFilters: computed(() => Boolean(filters.value.search || filters.value.groupId || filters.value.divergence !== 'all')),
    setFilter,
    setPage: (page: number) => write({ ...filters.value, page }),
    clear: () => {
      searchText.value = ''
      return write({ search: '', groupId: null, divergence: 'all', page: 1 })
    },
  }
}

/** A page of the result (only the counted items); off while `enabled` is false. */
export function useResult(executionId: Ref<string>, filters: Ref<ResultFilters>, enabled: Ref<boolean>) {
  return useQuery({
    queryKey: computed(() => stockCountKeys.result(executionId.value, filters.value)),
    queryFn: () => stockCountService.getResult(executionId.value, filters.value),
    enabled,
    placeholderData: keepPreviousData,
    retry: false,
  })
}

/** Every item of one divergence: the moved ones of the drawer, the divergent ones of the validation. */
export function useResultItems(executionId: Ref<string>, divergence: Divergence, enabled: Ref<boolean>) {
  return useQuery({
    queryKey: computed(() => stockCountKeys.resultItems(executionId.value, divergence)),
    queryFn: () => stockCountService.listAllResultItems(executionId.value, divergence),
    enabled,
    retry: false,
  })
}
