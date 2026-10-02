import { refDebounced } from '@vueuse/core'
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { SEARCH_DEBOUNCE_MS } from '../constants'
import { readTeamQuery, toTeamQuery } from '../schemas/filters.schema'
import type { MemberRole, MemberStatus, TeamFilters } from '../types'

/**
 * Filters of the team list, kept in the URL (Team 04 §8.3). Always router.replace:
 * typing a search must not fill the history.
 */
export function useTeamFilters() {
  const route = useRoute()
  const router = useRouter()

  const filters = computed<TeamFilters>(() => readTeamQuery(route.query))

  // The field updates on every key; only the URL waits for the pause
  const searchText = ref(filters.value.search)
  const debouncedSearch = refDebounced(searchText, SEARCH_DEBOUNCE_MS)

  async function write(next: TeamFilters): Promise<void> {
    await router.replace({ query: toTeamQuery(next) })
  }

  async function applySearch(): Promise<void> {
    const search = searchText.value.trim().slice(0, 100)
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
    hasActiveFilters: computed(() => Boolean(filters.value.search || filters.value.role || filters.value.status)),
    setSearch: (text: string) => {
      searchText.value = text
    },
    applySearch,
    setRole: (role: MemberRole | null) => write({ ...filters.value, role, page: 1 }),
    setStatus: (status: MemberStatus | null) => write({ ...filters.value, status, page: 1 }),
    setPage: (page: number) => write({ ...filters.value, page }),
    clear: async () => {
      searchText.value = ''
      await write({ search: '', role: null, status: null, page: 1 })
    },
  }
}
