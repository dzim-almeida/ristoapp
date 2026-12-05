import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { HISTORY_DEFAULTS, readHistoryQuery, toHistoryQuery } from '../schemas/filters.schema'
import type { HistoryFilters } from '../types'

/** Filters of the history of a routine, kept in the URL (§8). A new filter goes back to page 1. */
export function useHistoryFilters() {
  const route = useRoute()
  const router = useRouter()

  const filters = computed<HistoryFilters>(() => readHistoryQuery(route.query))

  async function write(next: HistoryFilters): Promise<void> {
    await router.replace({ query: toHistoryQuery(next) })
  }

  return {
    filters,
    hasActiveFilters: computed(() => JSON.stringify(filters.value) !== JSON.stringify({ ...HISTORY_DEFAULTS, page: filters.value.page })),
    setFilter: (change: Partial<HistoryFilters>) => write({ ...filters.value, page: 1, ...change }),
    setPage: (page: number) => write({ ...filters.value, page }),
    clear: () => write(HISTORY_DEFAULTS),
  }
}
