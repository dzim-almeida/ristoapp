import { keepPreviousData, useQuery, useQueryClient } from '@tanstack/vue-query'
import { refDebounced } from '@vueuse/core'
import { computed, ref, watch, type Ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { ALL_ITEMS_GROUP, ITEMS_PAGE_SIZE, SEARCH_DEBOUNCE_MS, SEARCH_MAX, stockCountKeys } from '../constants'
import { readItemsQuery, toItemsQuery } from '../schemas/filters.schema'
import { stockCountService } from '../service'
import type { ExecutionItem, ItemsFilters, ItemsQuery, Paginated } from '../types'

/** The tab, the search and the page of the measurement, kept in the URL (§8). */
export function useItemsFilters() {
  const route = useRoute()
  const router = useRouter()

  const filters = computed<ItemsFilters>(() => readItemsQuery(route.query))
  const searchText = ref(filters.value.search)
  const debouncedSearch = refDebounced(searchText, SEARCH_DEBOUNCE_MS)

  const write = (next: ItemsFilters) => router.replace({ query: toItemsQuery(next) })
  const setFilter = (change: Partial<ItemsFilters>) => write({ ...filters.value, page: 1, ...change })

  watch(debouncedSearch, (text) => {
    const search = text.trim().slice(0, SEARCH_MAX)
    if (search !== filters.value.search) void setFilter({ search })
  })
  watch(
    () => filters.value.search,
    (search) => {
      if (search !== searchText.value.trim()) searchText.value = search
    },
  )

  return { filters, searchText, setFilter, setPage: (page: number) => write({ ...filters.value, page }) }
}

/** The items of one frozen group (or of every one, `todos`), a page of 50. */
export function useExecutionItems(executionId: Ref<string>, groupId: Ref<string>, filters: Ref<ItemsFilters>) {
  const client = useQueryClient()
  const query = computed<ItemsQuery>(() => ({
    groupId: groupId.value === ALL_ITEMS_GROUP ? null : groupId.value,
    status: filters.value.tab === 'all' ? null : filters.value.tab,
    search: filters.value.search,
    page: filters.value.page,
    pageSize: ITEMS_PAGE_SIZE,
  }))

  const items = useQuery({
    queryKey: computed(() => stockCountKeys.items(executionId.value, query.value)),
    queryFn: () => stockCountService.listExecutionItems(executionId.value, query.value),
    placeholderData: keepPreviousData,
  })

  /**
   * The answer of a save goes into every cached page of the execution (§8), and only the counters
   * of the execution are read again: the list does not jump while the user types.
   */
  function replaceItem(item: ExecutionItem): void {
    client.setQueriesData<Paginated<ExecutionItem>>({ queryKey: ['stock-count', 'executions', 'detail', executionId.value, 'items'] }, (page) =>
      page ? { ...page, data: page.data.map((current) => (current.id === item.id ? item : current)) } : page,
    )
    void client.invalidateQueries({ queryKey: stockCountKeys.execution(executionId.value), exact: true })
    // The cook reads his own detail (Stock-Count 57)
    void client.invalidateQueries({ queryKey: stockCountKeys.cookExecution(executionId.value), exact: true })
    // The names of the "Há itens sem medição" dialog: read again the next time it opens
    void client.invalidateQueries({ queryKey: stockCountKeys.pendingItems(executionId.value) })
  }

  return { items, replaceItem }
}
