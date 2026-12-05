import { refDebounced } from '@vueuse/core'
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { SEARCH_DEBOUNCE_MS, SEARCH_MAX } from '../constants'
import { EXECUTIONS_DEFAULTS, readOverviewQuery, ROUTINES_DEFAULTS, toOverviewQuery } from '../schemas/filters.schema'
import type { ExecutionsFilters, OverviewFilters, OverviewTab, RoutinesFilters } from '../types'

/**
 * The tab and its filters, kept in the URL (Stock-Count 07 §8, as usePostingsFilters). Always
 * router.replace: typing a search must not fill the history. A new filter goes back to page 1, and
 * a new tab starts without filters.
 */
export function useOverviewFilters() {
  const route = useRoute()
  const router = useRouter()

  const filters = computed<OverviewFilters>(() => readOverviewQuery(route.query))
  const current = computed(() => (filters.value.tab === 'routines' ? filters.value.routines : filters.value.executions))

  // The field updates on every key; only the URL waits for the pause
  const searchText = ref(current.value.search)
  const debouncedSearch = refDebounced(searchText, SEARCH_DEBOUNCE_MS)

  async function write(next: OverviewFilters): Promise<void> {
    await router.replace({ query: toOverviewQuery(next) })
  }

  async function setRoutines(change: Partial<RoutinesFilters>): Promise<void> {
    await write({ ...filters.value, routines: { ...filters.value.routines, page: 1, ...change } })
  }

  async function setExecutions(change: Partial<ExecutionsFilters>): Promise<void> {
    await write({ ...filters.value, executions: { ...filters.value.executions, page: 1, ...change } })
  }

  async function applySearch(): Promise<void> {
    const search = searchText.value.trim().slice(0, SEARCH_MAX)
    if (search === current.value.search) return
    await (filters.value.tab === 'routines' ? setRoutines({ search }) : setExecutions({ search }))
  }

  watch(debouncedSearch, () => void applySearch())

  // Back/forward and a new tab: the field follows the URL
  watch(
    () => current.value.search,
    (search) => {
      if (search !== searchText.value.trim()) searchText.value = search
    },
  )

  return {
    filters,
    searchText,
    hasActiveFilters: computed(() => {
      const { page: _page, ...rest } = current.value
      return Object.values(rest).some(Boolean)
    }),
    applySearch,
    setRoutines,
    setExecutions,
    setTab: async (tab: OverviewTab) => {
      if (tab === filters.value.tab) return
      searchText.value = ''
      await write({ tab, routines: ROUTINES_DEFAULTS, executions: EXECUTIONS_DEFAULTS })
    },
    setPage: (page: number) =>
      filters.value.tab === 'routines'
        ? write({ ...filters.value, routines: { ...filters.value.routines, page } })
        : write({ ...filters.value, executions: { ...filters.value.executions, page } }),
    clear: async () => {
      searchText.value = ''
      await write({ tab: filters.value.tab, routines: ROUTINES_DEFAULTS, executions: EXECUTIONS_DEFAULTS })
    },
  }
}
