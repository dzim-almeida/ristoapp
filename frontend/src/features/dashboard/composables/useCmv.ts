import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { dashboardKeys } from '../constants'
import { toPeriodParams } from '../schemas/period-query.schema'
import { dashboardService } from '../service'
import type { PeriodChoice } from '../types'

/** Everything that comes from the cycles. Coming back from a count or a posting always asks again (Dashboard 07 §4.2). */
export function useCmv(period: Ref<PeriodChoice | null>) {
  return useQuery({
    queryKey: computed(() => dashboardKeys.of('cmv', toPeriodParams(period.value))),
    queryFn: () => dashboardService.getCmv(period.value),
    refetchOnMount: 'always',
  })
}
