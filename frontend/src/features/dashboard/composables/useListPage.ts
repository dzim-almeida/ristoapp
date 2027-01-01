import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { dashboardKeys } from '../constants'
import { toPeriodParams } from '../schemas/period-query.schema'
import type { Paginated, PeriodChoice } from '../types'

/** What the frame of the page needs to know of its list. */
export interface ListPageState {
  total: number
  pages: number
  /** Rows on this page. */
  count: number
  /** Nothing to show yet. */
  loading: boolean
  /** The rows are of the page or filter before. */
  busy: boolean
  error: Error | null
  retrying: boolean
}

interface PageOf<Row, Filters> {
  route: 'items' | 'dishes' | 'prices' | 'suppliers'
  period: Ref<PeriodChoice | null>
  filters: Ref<Filters>
  load: (period: PeriodChoice | null, filters: Filters) => Promise<Paginated<Row>>
  enabled?: Ref<boolean>
}

/** A page of a list. Another page or filter keeps the rows on screen meanwhile; another period never does. */
export function useListPage<Row, Filters>({ route, period, filters, load, enabled }: PageOf<Row, Filters>) {
  // A new function for each period: with the same one, the query library would go on showing the rows it already keeps
  const kept = computed(() => {
    const asked = JSON.stringify(toPeriodParams(period.value))
    return (rows: Paginated<Row> | undefined, before?: { queryKey: readonly unknown[] }) => (JSON.stringify(before?.queryKey[2]) === asked ? rows : undefined)
  })
  const query = useQuery({
    queryKey: computed(() => dashboardKeys.of(route, toPeriodParams(period.value), 'page', filters.value)),
    queryFn: () => load(period.value, filters.value),
    enabled,
    refetchOnMount: 'always' as const,
    placeholderData: kept,
  })

  const page = computed(() => query.data.value)
  return {
    rows: computed(() => page.value?.data ?? []),
    state: computed<ListPageState>(() => ({
      total: page.value?.meta.total_items ?? 0,
      pages: page.value?.meta.total_pages ?? 0,
      count: page.value?.data.length ?? 0,
      loading: !page.value,
      busy: query.isPlaceholderData.value,
      error: page.value ? null : query.error.value,
      retrying: query.isFetching.value,
    })),
    retry: () => void query.refetch(),
  }
}
