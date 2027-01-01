import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { dashboardKeys, GROUP_ITEMS_PAGE_SIZE } from '../constants'
import { toPeriodParams } from '../schemas/period-query.schema'
import { dashboardService } from '../service'
import type { PeriodChoice } from '../types'

/** The largest items of a group of the CMV, only while it is open. */
export function useGroupItems(period: Ref<PeriodChoice | null>, groupId: Ref<string | null>) {
  return useQuery({
    queryKey: computed(() => dashboardKeys.of('items', toPeriodParams(period.value), groupId.value)),
    queryFn: () => dashboardService.getItems(period.value, { groupId: groupId.value!, page: 1, pageSize: GROUP_ITEMS_PAGE_SIZE }),
    enabled: computed(() => groupId.value !== null),
    refetchOnMount: 'always',
  })
}
