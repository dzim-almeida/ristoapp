import { refDebounced } from '@vueuse/core'
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { SEARCH_DEBOUNCE_MS, SEARCH_MAX } from '../constants'
import { EXECUTIONS_DEFAULTS, readOverviewQuery, toOverviewQuery } from '../schemas/filters.schema'
import type { ExecutionsFilters } from '../types'

/**
 * The filters of the executions list, kept in the URL (Stock-Count 07 §8, as usePostingsFilters).
 * Always router.replace: typing a search must not fill the history. A new filter goes back to page 1.
 */
export function useOverviewFilters() {
  const route = useRoute()
  const router = useRouter()

  const filters = computed<ExecutionsFilters>(() => readOverviewQuery(route.query))

  // The field updates on every key; only the URL waits for the pause
  const searchText = ref(filters.value.search)
  const debouncedSearch = refDebounced(searchText, SEARCH_DEBOUNCE_MS)

  async function write(next: ExecutionsFilters): Promise<void> {
    await router.replace({ query: toOverviewQuery(next) })
  }

  async function setFilters(change: Partial<ExecutionsFilters>): Promise<void> {
    await write({ ...filters.value, page: 1, ...change })
  }

  async function applySearch(): Promise<void> {
    const search = searchText.value.trim().slice(0, SEARCH_MAX)
    if (search === filters.value.search) return
    await setFilters({ search })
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
      const { page: _page, ...rest } = filters.value
      return Object.values(rest).some(Boolean)
    }),
    applySearch,
    setFilters,
    setPage: (page: number) => write({ ...filters.value, page }),
    clear: async () => {
      searchText.value = ''
      await write(EXECUTIONS_DEFAULTS)
    },
  }
}
