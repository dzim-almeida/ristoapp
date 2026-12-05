import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'
import type { ExecutionsQuery, HistoryFilters } from '../types'
import { historyDays } from '../utils'

/** The executions of one routine (GET /executions?routine_id=), newest first. */
export function useRoutineHistory(routineId: Ref<string>, filters: Ref<HistoryFilters>, now: Date) {
  const query = computed<ExecutionsQuery>(() => ({
    routineId: routineId.value,
    search: '',
    origin: null,
    responsibleId: filters.value.responsibleId,
    status: filters.value.status,
    page: filters.value.page,
    ...historyDays(filters.value.period, now),
  }))
  return useQuery({
    queryKey: computed(() => stockCountKeys.routineHistory(routineId.value, query.value)),
    queryFn: () => stockCountService.listExecutions(query.value),
    enabled: computed(() => routineId.value !== ''),
    placeholderData: keepPreviousData,
  })
}
