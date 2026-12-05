import { refDebounced } from '@vueuse/core'
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { DEFAULT_PERIOD, SEARCH_DEBOUNCE_MS, SEARCH_MAX } from '../constants'
import { MOVEMENTS_QUERY_KEYS, readMovementsQuery, toMovementsQuery } from '../schemas/filters.schema'
import type { MovementOrigin, MovementsFilters, MovementTypeFilter, PeriodPreset } from '../types'

const DEFAULTS: MovementsFilters = {
  search: '',
  type: null,
  origin: null,
  categoryId: null,
  period: DEFAULT_PERIOD,
  from: null,
  to: null,
  page: 1,
}

/**
 * Filters of the movements page, kept in the URL (Transactions 05 §7.2, as useInventoryFilters).
 * Always router.replace: typing a search must not fill the history. Any change goes back to
 * page 1.
 */
export function useMovementsFilters() {
  const route = useRoute()
  const router = useRouter()

  const filters = computed<MovementsFilters>(() => readMovementsQuery(route.query))

  // "Personalizado" chosen but no days yet: the calendar shows, the URL stays as it is
  const pendingCustom = ref(false)
  const periodChoice = computed<PeriodPreset>(() => (pendingCustom.value ? 'personalizado' : filters.value.period))

  // The field updates on every key; only the URL waits for the pause
  const searchText = ref(filters.value.search)
  const debouncedSearch = refDebounced(searchText, SEARCH_DEBOUNCE_MS)

  // The keys of the other tab (aba, the losses filters) stay: each tab keeps its own (Transactions 20)
  async function write(next: MovementsFilters): Promise<void> {
    const others = Object.fromEntries(Object.entries(route.query).filter(([key]) => !MOVEMENTS_QUERY_KEYS.has(key)))
    await router.replace({ query: { ...others, ...toMovementsQuery(next) } })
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

  async function setPeriod(period: PeriodPreset): Promise<void> {
    // The dashboard period only comes by link (Transactions 21 D2)
    if (period === 'painel') return
    if (period === 'personalizado') {
      if (filters.value.period !== 'personalizado') pendingCustom.value = true
      return
    }
    pendingCustom.value = false
    await write({ ...filters.value, period, from: null, to: null, page: 1 })
  }

  async function setCustomRange(range: { start: string | null; end: string | null }): Promise<void> {
    if (!range.start || !range.end) return
    pendingCustom.value = false
    await write({ ...filters.value, period: 'personalizado', from: range.start, to: range.end, page: 1 })
  }

  return {
    filters,
    periodChoice,
    searchText,
    hasActiveFilters: computed(() => {
      const { search, type, origin, categoryId, period } = filters.value
      return Boolean(search || type || origin || categoryId || period !== DEFAULT_PERIOD)
    }),
    applySearch,
    setType: (type: MovementTypeFilter | null) => write({ ...filters.value, type, page: 1 }),
    setOrigin: (origin: MovementOrigin | null) => write({ ...filters.value, origin, page: 1 }),
    setCategory: (categoryId: string | null) => write({ ...filters.value, categoryId, page: 1 }),
    setPeriod,
    setCustomRange,
    setPage: (page: number) => write({ ...filters.value, page }),
    clear: async () => {
      searchText.value = ''
      pendingCustom.value = false
      await write(DEFAULTS)
    },
  }
}
