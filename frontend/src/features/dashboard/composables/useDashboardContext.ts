import { useQuery } from '@tanstack/vue-query'

import { dashboardKeys, STALE_TIME_MS } from '../constants'
import { dashboardService } from '../service'
import { retryOnce } from '../utils'

/** The context of the header and of the cycle selectors. The sections do not wait for it (Dashboard 07 D1). */
export function useDashboardContext() {
  return useQuery({
    queryKey: dashboardKeys.context,
    queryFn: () => dashboardService.getContext(),
    staleTime: STALE_TIME_MS,
    retry: retryOnce,
  })
}
