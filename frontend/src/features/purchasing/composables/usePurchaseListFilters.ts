import { refDebounced } from '@vueuse/core'
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { SEARCH_DEBOUNCE_MS } from '../constants'
import { readPurchaseListQuery, toPurchaseListQuery } from '../schemas/purchase-list-filters.schema'
import { PURCHASE_SEARCH_MAX } from '../schemas/purchase.schema'
import type { PurchaseListFilters } from '../types'

/** Filters of the list of purchase lists, kept in the URL (Purchasing 15 §8.2, as usePurchaseFilters does, without tabs). */
export function usePurchaseListFilters() {
  const route = useRoute()
  const router = useRouter()

  const filters = computed<PurchaseListFilters>(() => readPurchaseListQuery(route.query))

  const searchText = ref(filters.value.search)
  const debouncedSearch = refDebounced(searchText, SEARCH_DEBOUNCE_MS)

  async function write(next: PurchaseListFilters): Promise<void> {
    await router.replace({ query: toPurchaseListQuery(next) })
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
    hasActiveFilters: computed(() => Boolean(filters.value.search) || filters.value.status !== 'all'),
    applySearch,
    setPage: (page: number) => write({ ...filters.value, page }),
    setStatus: (status: PurchaseListFilters['status']) => write({ ...filters.value, status, page: 1 }),
    clear: async () => {
      searchText.value = ''
      await write({ status: 'all', search: '', page: 1 })
    },
  }
}
