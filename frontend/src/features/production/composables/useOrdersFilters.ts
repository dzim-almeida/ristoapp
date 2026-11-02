import { refDebounced } from '@vueuse/core'
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { ORDER_SEARCH_MAX, SEARCH_DEBOUNCE_MS } from '../constants'
import { readOrdersQuery, toOrdersQuery } from '../schemas/filters.schema'
import type { OrdersFilters, OrderStatus, PeriodPreset } from '../types'

const DEFAULTS: OrdersFilters = {
  search: '',
  status: null,
  categoryId: null,
  period: 'todos',
  from: null,
  to: null,
  page: 1,
}

/**
 * Filters of the order list, kept in the URL (Production 04 §8, as useRecipesFilters).
 * Always router.replace: typing a search must not fill the history.
 */
export function useOrdersFilters() {
  const route = useRoute()
  const router = useRouter()

  const filters = computed<OrdersFilters>(() => readOrdersQuery(route.query))

  // "Personalizado" chosen but no days yet: the calendar shows, the URL stays as it is
  const pendingCustom = ref(false)
  const periodChoice = computed<PeriodPreset>(() => (pendingCustom.value ? 'personalizado' : filters.value.period))

  // The field updates on every key; only the URL waits for the pause
  const searchText = ref(filters.value.search)
  const debouncedSearch = refDebounced(searchText, SEARCH_DEBOUNCE_MS)

  async function write(next: OrdersFilters): Promise<void> {
    await router.replace({ query: toOrdersQuery(next) })
  }

  async function applySearch(): Promise<void> {
    const search = searchText.value.trim().slice(0, ORDER_SEARCH_MAX)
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
      const { search, status, categoryId, period } = filters.value
      return Boolean(search || status || categoryId || period !== 'todos')
    }),
    applySearch,
    setStatus: (status: OrderStatus | null) => write({ ...filters.value, status, page: 1 }),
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
