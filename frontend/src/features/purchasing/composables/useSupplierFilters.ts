import { refDebounced } from '@vueuse/core'
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { SEARCH_DEBOUNCE_MS } from '../constants'
import { readSupplierQuery, toSupplierQuery } from '../schemas/supplier-filters.schema'
import { SUPPLIER_NAME_MAX } from '../schemas/supplier.schema'
import type { SupplierFilters, SupplierStatusFilter } from '../types'

/** Filters of the supplier list, kept in the URL (Purchasing 01 §8.4, as useGroupFilters does). */
export function useSupplierFilters() {
  const route = useRoute()
  const router = useRouter()

  const filters = computed<SupplierFilters>(() => readSupplierQuery(route.query))

  const searchText = ref(filters.value.search)
  const debouncedSearch = refDebounced(searchText, SEARCH_DEBOUNCE_MS)

  async function write(next: SupplierFilters): Promise<void> {
    await router.replace({ query: toSupplierQuery(next) })
  }

  async function applySearch(): Promise<void> {
    const search = searchText.value.trim().slice(0, SUPPLIER_NAME_MAX)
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
    setStatus: (status: SupplierStatusFilter) => write({ ...filters.value, status, page: 1 }),
    clear: async () => {
      searchText.value = ''
      await write({ search: '', status: 'all', page: 1 })
    },
  }
}
