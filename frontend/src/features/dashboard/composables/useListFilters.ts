import { refDebounced } from '@vueuse/core'
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { SEARCH_DEBOUNCE_MS, SEARCH_MAX_LENGTH } from '../constants'
import { type ListFilters, type ListName, readListQuery, toListQuery } from '../schemas/list-filters.schema'
import { readPeriodQuery, toPeriodQuery } from '../schemas/period-query.schema'

/** The filters of a "Ver todos" page, kept in the URL beside the period. */
export function useListFilters(list: ListName) {
  const route = useRoute()
  const router = useRouter()

  const filters = computed<ListFilters>(() => readListQuery(list, route.query))

  async function write(next: ListFilters): Promise<void> {
    await router.replace({ query: { ...toPeriodQuery(readPeriodQuery(route.query)), ...toListQuery(list, next) } })
  }
  /** Another filter is another list: it starts at the first page. */
  const change = (next: Partial<ListFilters>): Promise<void> => write({ ...filters.value, page: 1, ...next })

  const searchText = ref(filters.value.search)
  async function applySearch(): Promise<void> {
    const search = searchText.value.trim().slice(0, SEARCH_MAX_LENGTH)
    if (search !== filters.value.search) await change({ search })
  }
  watch(refDebounced(searchText, SEARCH_DEBOUNCE_MS), () => void applySearch())
  // Back and forward: the field follows the URL
  watch(
    () => filters.value.search,
    (search) => {
      if (search !== searchText.value.trim()) searchText.value = search
    },
  )

  async function clear(): Promise<void> {
    searchText.value = ''
    await change({ search: '', groupId: null, outOfChart: false, direction: null })
  }

  return {
    filters,
    searchText,
    /** What narrows the list; the order does not. */
    narrowed: computed(() => {
      const { search, groupId, outOfChart, direction } = filters.value
      return Boolean(search || groupId || outOfChart || direction)
    }),
    change,
    applySearch,
    clear,
    setPage: (page: number) => write({ ...filters.value, page }),
  }
}
export type ListState = ReturnType<typeof useListFilters>
