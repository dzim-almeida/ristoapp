import { useQuery } from '@tanstack/vue-query'
import type { Ref } from 'vue'

import { SALES_STATUS_STALE_MS, stockCountKeys } from '../constants'
import { stockCountService } from '../service'

/** GET /sales/status for the late sales notice; a failure stays silent (§9.3). */
export function useSalesStatus(enabled: Ref<boolean>) {
  return useQuery({
    queryKey: stockCountKeys.salesStatus,
    queryFn: () => stockCountService.getSalesStatus(),
    enabled,
    retry: false,
    staleTime: SALES_STATUS_STALE_MS,
  })
}
