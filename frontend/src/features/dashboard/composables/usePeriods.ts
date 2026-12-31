import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { dashboardKeys } from '../constants'
import { toPeriodParams } from '../schemas/period-query.schema'
import { dashboardService } from '../service'
import type { PeriodChoice } from '../types'

/** The options of the period field and the period in use. */
export function usePeriods(period: Ref<PeriodChoice | null>) {
  return useQuery({
    queryKey: computed(() => dashboardKeys.of('periods', toPeriodParams(period.value))),
    queryFn: () => dashboardService.getPeriods(period.value),
    refetchOnMount: 'always',
  })
}
