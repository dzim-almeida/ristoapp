import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'
import type { Paginated, RoutineListEntry, RoutinesFilters } from '../types'
import { routineSituation } from '../utils'

/** Largest page of the API: a situation filtered in the browser reads every active routine at once. */
const CLIENT_FILTER_PAGE_SIZE = 100

/**
 * Page of the routines. "Programada", "Em andamento" and "Aguardando validação" are derived from the
 * open execution and filtered here, over one page of up to 100 active routines (D5): the rows of
 * that page that match, on a single page.
 */
export function useRoutines(filters: Ref<RoutinesFilters>) {
  const clientFilter = computed(() => filters.value.situation !== null && filters.value.situation !== 'paused')
  const query = useQuery({
    queryKey: computed(() => stockCountKeys.routines(clientFilter.value ? { ...filters.value, page: 1 } : filters.value)),
    queryFn: () =>
      clientFilter.value
        ? stockCountService.listRoutines({ ...filters.value, page: 1 }, CLIENT_FILTER_PAGE_SIZE)
        : stockCountService.listRoutines(filters.value),
    placeholderData: keepPreviousData,
  })

  const page = computed<Paginated<RoutineListEntry> | undefined>(() => {
    const current = query.data.value
    if (!current || !clientFilter.value) return current
    const data = current.data.filter((routine) => routineSituation(routine) === filters.value.situation)
    return { data, meta: { page: 1, page_size: data.length, total_items: data.length, total_pages: 1 } }
  })

  return { query, page }
}
