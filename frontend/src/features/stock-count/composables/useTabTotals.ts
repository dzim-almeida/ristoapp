import { useQuery } from '@tanstack/vue-query'
import { computed } from 'vue'

import { EXECUTIONS_DEFAULTS, ROUTINES_DEFAULTS } from '../schemas/filters.schema'
import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'

/** The totals beside the tabs: two one-row reads without filters, so both always show (D7). */
export function useTabTotals() {
  const routines = useQuery({
    queryKey: stockCountKeys.routinesTotal,
    queryFn: () => stockCountService.listRoutines(ROUTINES_DEFAULTS, 1),
  })
  const executions = useQuery({
    queryKey: stockCountKeys.executionsTotal,
    queryFn: () => stockCountService.listExecutions({ ...EXECUTIONS_DEFAULTS, dateFrom: null, dateTo: null }, 1),
  })
  return {
    routines: computed(() => routines.data.value?.meta.total_items ?? null),
    executions: computed(() => executions.data.value?.meta.total_items ?? null),
  }
}
