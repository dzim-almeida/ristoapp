import { refDebounced } from '@vueuse/core'
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { SEARCH_DEBOUNCE_MS, SEARCH_MAX } from '../constants'
import { readGroupsQuery, toGroupsQuery } from '../schemas/filters.schema'
import type { GroupsFilters } from '../types'

const DEFAULTS: GroupsFilters = { search: '', categoryId: null, status: null, page: 1 }

/**
 * Filters of the groups list, kept in the URL (Stock-Count 08 §8, as useOverviewFilters). Always
 * router.replace; a new filter goes back to page 1.
 */
export function useGroupsFilters() {
  const route = useRoute()
  const router = useRouter()

  const filters = computed<GroupsFilters>(() => readGroupsQuery(route.query))
  const searchText = ref(filters.value.search)
  const debouncedSearch = refDebounced(searchText, SEARCH_DEBOUNCE_MS)

  async function write(next: GroupsFilters): Promise<void> {
    await router.replace({ query: toGroupsQuery(next) })
  }

  async function setFilter(change: Partial<GroupsFilters>): Promise<void> {
    await write({ ...filters.value, page: 1, ...change })
  }

  async function applySearch(): Promise<void> {
    const search = searchText.value.trim().slice(0, SEARCH_MAX)
    if (search !== filters.value.search) await setFilter({ search })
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
    hasActiveFilters: computed(() => Boolean(filters.value.search || filters.value.categoryId || filters.value.status)),
    applySearch,
    setFilter,
    setPage: (page: number) => write({ ...filters.value, page }),
    clear: async () => {
      searchText.value = ''
      await write(DEFAULTS)
    },
  }
}
