import { refDebounced } from '@vueuse/core'
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { SEARCH_DEBOUNCE_MS } from '../constants'
import { readPurchaseQuery, toPurchaseQuery } from '../schemas/purchase-filters.schema'
import { PURCHASE_SEARCH_MAX } from '../schemas/purchase.schema'
import type { PurchaseFilters, PurchaseStatusFilter, PurchaseTab } from '../types'

/** Filters of the purchase list, kept in the URL (Purchasing 05 §8.4, as useSupplierFilters does). */
export function usePurchaseFilters() {
  const route = useRoute()
  const router = useRouter()

  const filters = computed<PurchaseFilters>(() => readPurchaseQuery(route.query))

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

  return {
    filters,
    searchText,
    hasActiveFilters: computed(
      () => Boolean(filters.value.search) || (filters.value.tab === 'purchases' && filters.value.status !== 'all'),
    ),
    applySearch,
    setPage: (page: number) => write({ ...filters.value, page }),
    // The tab keeps the search; the status belongs to the Compras tab only
    setTab: (tab: PurchaseTab) => write({ ...filters.value, tab, status: 'all', page: 1 }),
    setStatus: (status: PurchaseStatusFilter) => write({ ...filters.value, status, page: 1 }),
    clear: async () => {
      searchText.value = ''
      await write({ tab: filters.value.tab, status: 'all', search: '', page: 1 })
    },
  }
}
