import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { dashboardKeys } from '../constants'
import { toPeriodParams } from '../schemas/period-query.schema'
import { dashboardService } from '../service'
import type { PeriodChoice } from '../types'

/** The dishes of the chart. */
export function useDishChart(period: Ref<PeriodChoice | null>) {
  return useQuery({
    queryKey: computed(() => dashboardKeys.of('dishes/chart', toPeriodParams(period.value))),
    queryFn: () => dashboardService.getDishChart(period.value),
    refetchOnMount: 'always',
  })
}
