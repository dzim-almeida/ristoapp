import { refDebounced } from '@vueuse/core'
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { SEARCH_DEBOUNCE_MS, SEARCH_MAX } from '../constants'
import { readShortfallsQuery, toShortfallsQuery } from '../schemas/filters.schema'
import type { ShortfallReasonFilter, ShortfallsFilters } from '../types'

/** Filters of the shortfalls in the URL (§5), as the history: replace, and page 1 on a change. */
export function useShortfallsFilters() {
  const route = useRoute()
  const router = useRouter()

  const filters = computed<ShortfallsFilters>(() => readShortfallsQuery(route.query))
  const searchText = ref(filters.value.search)
  const debouncedSearch = refDebounced(searchText, SEARCH_DEBOUNCE_MS)

  async function write(next: ShortfallsFilters): Promise<void> {
    await router.replace({ query: toShortfallsQuery(next) })
  }

  async function applySearch(): Promise<void> {
    const search = searchText.value.trim().slice(0, SEARCH_MAX)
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
    hasActiveFilters: computed(() => Boolean(filters.value.search || filters.value.reason)),
    applySearch,
    setReason: (reason: ShortfallReasonFilter | null) => write({ ...filters.value, reason, page: 1 }),
    setPage: (page: number) => write({ ...filters.value, page }),
    clear: async () => {
      searchText.value = ''
      await write({ search: '', reason: null, page: 1 })
    },
  }
}
