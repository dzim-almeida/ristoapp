import { refDebounced } from '@vueuse/core'
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { SEARCH_DEBOUNCE_MS } from '../constants'
import { readGroupQuery, toGroupQuery } from '../schemas/group-filters.schema'
import { GROUP_NAME_MAX } from '../schemas/group.schema'
import type { GroupCmvFilter, GroupFilters } from '../types'

/** Filters of the group list, kept in the URL (Inventory 48 §8.1, as useCategoryFilters did). */
export function useGroupFilters() {
  const route = useRoute()
  const router = useRouter()

  const filters = computed<GroupFilters>(() => readGroupQuery(route.query))

  const searchText = ref(filters.value.search)
  const debouncedSearch = refDebounced(searchText, SEARCH_DEBOUNCE_MS)

  async function write(next: GroupFilters): Promise<void> {
    await router.replace({ query: toGroupQuery(next) })
  }

  async function applySearch(): Promise<void> {
    const search = searchText.value.trim().slice(0, GROUP_NAME_MAX)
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
    hasActiveFilters: computed(() => Boolean(filters.value.search) || filters.value.cmv !== 'all'),
    applySearch,
    setPage: (page: number) => write({ ...filters.value, page }),
    setCmv: (cmv: GroupCmvFilter) => write({ ...filters.value, cmv, page: 1 }),
    clear: async () => {
      searchText.value = ''
      await write({ search: '', page: 1, cmv: 'all' })
    },
  }
}
