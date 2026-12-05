import { refDebounced } from '@vueuse/core'
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { SEARCH_DEBOUNCE_MS, SEARCH_MAX } from '../constants'
import { LOSSES_DEFAULTS, LOSSES_QUERY_KEYS, readLossesQuery, toLossesQuery } from '../schemas/losses-filters.schema'
import type { LossCause, LossesFilters, LossPeriod } from '../types'

/**
 * Filters of the losses tab, kept in the URL with keys of their own (Transactions 20 §5.3), as
 * useMovementsFilters: router.replace, a pause before the search, page 1 after any change.
 */
export function useDeclaredLossesFilters() {
  const route = useRoute()
  const router = useRouter()

  const filters = computed<LossesFilters>(() => readLossesQuery(route.query))
  const searchText = ref(filters.value.search)
  const debouncedSearch = refDebounced(searchText, SEARCH_DEBOUNCE_MS)

  // The other tab's keys (aba, the movements filters) stay
  async function write(next: LossesFilters): Promise<void> {
    const others = Object.fromEntries(Object.entries(route.query).filter(([key]) => !LOSSES_QUERY_KEYS.has(key)))
    await router.replace({ query: { ...others, ...toLossesQuery(next) } })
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
    hasActiveFilters: computed(() => {
      const { search, actorId, cause, period } = filters.value
      return Boolean(search || actorId || cause || period !== LOSSES_DEFAULTS.period)
    }),
    applySearch,
    setActor: (actorId: string | null) => write({ ...filters.value, actorId, page: 1 }),
    setCause: (cause: LossCause | null) => write({ ...filters.value, cause, page: 1 }),
    // The dashboard period only comes by link (Transactions 21 D2); another one drops its instants
    setPeriod: async (period: LossPeriod) => {
      if (period === 'painel') return
      await write({ ...filters.value, period, from: null, to: null, page: 1 })
    },
    setPage: (page: number) => write({ ...filters.value, page }),
    clear: async () => {
      searchText.value = ''
      await write(LOSSES_DEFAULTS)
    },
  }
}
