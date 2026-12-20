import { refDebounced } from '@vueuse/core'
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { SEARCH_DEBOUNCE_MS } from '../constants'
import { readPurchaseQuery, toPurchaseQuery } from '../schemas/purchase-filters.schema'
import { PURCHASE_SEARCH_MAX } from '../schemas/purchase.schema'
import type { PurchaseFilters, PurchasePeriodPreset, PurchaseStatusFilter, PurchaseTab } from '../types'

const NO_PERIOD: PurchaseFilters['period'] = { preset: 'todo', start: null, end: null }

/** Filters of the purchase list, kept in the URL (Purchasing 05 §8.4, as useSupplierFilters does). */
export function usePurchaseFilters() {
  const route = useRoute()
  const router = useRouter()

  const filters = computed<PurchaseFilters>(() => readPurchaseQuery(route.query))

  // "Personalizado" chosen but no days yet: the calendar shows, the URL stays as it is (as Movimentações)
  const pendingCustom = ref(false)
  const periodChoice = computed<PurchasePeriodPreset>(() => (pendingCustom.value ? 'personalizado' : filters.value.period.preset))

  const searchText = ref(filters.value.search)
  const debouncedSearch = refDebounced(searchText, SEARCH_DEBOUNCE_MS)

  async function write(next: PurchaseFilters): Promise<void> {
    await router.replace({ query: toPurchaseQuery(next) })
  }

  async function applySearch(): Promise<void> {
    const search = searchText.value.trim().slice(0, PURCHASE_SEARCH_MAX)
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

  async function setPeriod(preset: PurchasePeriodPreset): Promise<void> {
    if (preset === 'personalizado') {
      if (filters.value.period.preset !== 'personalizado') pendingCustom.value = true
      return
    }
    pendingCustom.value = false
    await write({ ...filters.value, period: { preset, start: null, end: null }, page: 1 })
  }

  async function setCustomRange(range: { start: string | null; end: string | null }): Promise<void> {
    if (!range.start || !range.end) return
    pendingCustom.value = false
    await write({ ...filters.value, period: { preset: 'personalizado', start: range.start, end: range.end }, page: 1 })
  }

  return {
    filters,
    periodChoice,
    searchText,
    hasActiveFilters: computed(
      () =>
        Boolean(filters.value.search) ||
        (filters.value.tab === 'purchases' &&
          (filters.value.status !== 'all' || filters.value.period.preset !== 'todo' || Boolean(filters.value.supplierId))),
    ),
    applySearch,
    setPage: (page: number) => write({ ...filters.value, page }),
    // The tab keeps the search; the status, the period and the supplier belong to the Compras tab only
    setTab: async (tab: PurchaseTab) => {
      pendingCustom.value = false
      await write({ ...filters.value, tab, status: 'all', period: NO_PERIOD, supplierId: null, page: 1 })
    },
    setStatus: (status: PurchaseStatusFilter) => write({ ...filters.value, status, page: 1 }),
    setPeriod,
    setCustomRange,
    setSupplier: (supplierId: string | null) => write({ ...filters.value, supplierId, page: 1 }),
    clear: async () => {
      searchText.value = ''
      pendingCustom.value = false
      await write({ tab: filters.value.tab, status: 'all', search: '', page: 1, period: NO_PERIOD, supplierId: null })
    },
  }
}
