import { refDebounced } from '@vueuse/core'
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { SEARCH_DEBOUNCE_MS, SEARCH_MAX } from '../constants'
import { readPostingsQuery, toPostingsQuery } from '../schemas/filters.schema'
import type { PeriodPreset, PostingSource, PostingStatus, PostingsFilters } from '../types'

const DEFAULTS: PostingsFilters = { search: '', status: null, source: null, period: null, page: 1 }

/**
 * Filters of the history, kept in the URL (Sales 10 §8, as useMovementsFilters). Always
 * router.replace: typing a search must not fill the history. Any change goes back to page 1.
 */
export function usePostingsFilters() {
  const route = useRoute()
  const router = useRouter()

  const filters = computed<PostingsFilters>(() => readPostingsQuery(route.query))

  // The field updates on every key; only the URL waits for the pause
  const searchText = ref(filters.value.search)
  const debouncedSearch = refDebounced(searchText, SEARCH_DEBOUNCE_MS)

  async function write(next: PostingsFilters): Promise<void> {
    await router.replace({ query: toPostingsQuery(next) })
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
      const { search, status, source, period } = filters.value
      return Boolean(search || status || source || period)
    }),
    applySearch,
    setStatus: (status: PostingStatus | null) => write({ ...filters.value, status, page: 1 }),
    setSource: (source: PostingSource | null) => write({ ...filters.value, source, page: 1 }),
    setPeriod: (period: PeriodPreset | null) => write({ ...filters.value, period, page: 1 }),
    setPage: (page: number) => write({ ...filters.value, page }),
    clear: async () => {
      searchText.value = ''
      await write(DEFAULTS)
    },
  }
}
