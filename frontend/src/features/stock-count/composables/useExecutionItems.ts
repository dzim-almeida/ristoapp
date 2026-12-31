import { useQuery, useQueryClient, type QueryKey } from '@tanstack/vue-query'
import { refDebounced } from '@vueuse/core'
import { computed, onScopeDispose, ref, watch, type Ref } from 'vue'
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
    // The previous list stays only for another page or search of the same one; another tab or group shows the skeleton
    placeholderData: (previous, previousQuery) => {
      const [, , , id, , was] = (previousQuery?.queryKey ?? []) as Partial<ReturnType<typeof stockCountKeys.items>>
      return id === executionId.value && was?.groupId === query.value.groupId && was.status === query.value.status ? previous : undefined
    },
  })

  // A list saved into keeps the measured item while the person is on it, whatever its tab says; on the way
  // out (another list or another screen) it leaves the cache, so that coming back reads it again
  let outdated: QueryKey | null = null
  function dropOutdated(): void {
    if (outdated) client.removeQueries({ queryKey: outdated, exact: true })
    outdated = null
  }
  watch(() => JSON.stringify(stockCountKeys.items(executionId.value, query.value)), dropOutdated)
  onScopeDispose(dropOutdated)

  /**
   * The answer of a save goes into the cached lists of the execution (§8). The list on screen is not read
   * again, so it does not jump while the user types; the others leave the cache, and only the counters of
   * the execution are read again.
   */
  function replaceItem(item: ExecutionItem): void {
    const lists: QueryKey = ['stock-count', 'executions', 'detail', executionId.value, 'items']
    const active = stockCountKeys.items(executionId.value, query.value)
    const onScreen = client.getQueryData<Paginated<ExecutionItem>>(active)?.data.some((current) => current.id === item.id) ?? false
    client.setQueriesData<Paginated<ExecutionItem>>({ queryKey: lists }, (page) =>
      page ? { ...page, data: page.data.map((current) => (current.id === item.id ? item : current)) } : page,
    )
    client.removeQueries({ queryKey: lists, type: 'inactive' })
    if (onScreen) outdated = active
    // Sent by a card that already left: the list on screen may have been asked before the write
    else void client.cancelQueries({ queryKey: active, exact: true }).then(() => client.invalidateQueries({ queryKey: active, exact: true }))
    void client.invalidateQueries({ queryKey: stockCountKeys.execution(executionId.value), exact: true })
    // The cook reads his own detail (Stock-Count 57)
    void client.invalidateQueries({ queryKey: stockCountKeys.cookExecution(executionId.value), exact: true })
    // The names of the "Há itens sem medição" dialog: read again the next time it opens
    void client.invalidateQueries({ queryKey: stockCountKeys.pendingItems(executionId.value) })
  }

  return { items, replaceItem }
}
