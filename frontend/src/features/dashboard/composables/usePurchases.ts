import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { dashboardKeys } from '../constants'
import { toPeriodParams } from '../schemas/period-query.schema'
import { dashboardService } from '../service'
import type { PeriodChoice } from '../types'

/** The prices and the suppliers of the period. */
export function usePurchases(period: Ref<PeriodChoice | null>) {
  return useQuery({
    queryKey: computed(() => dashboardKeys.of('purchases', toPeriodParams(period.value))),
    queryFn: () => dashboardService.getPurchases(period.value),
    refetchOnMount: 'always',
  })
}
