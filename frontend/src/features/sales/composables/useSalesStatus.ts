import { useQuery } from '@tanstack/vue-query'

import { salesKeys } from '../constants'
import { salesService } from '../service'

/** How far the sales are posted and the rhythm (Sales 09): the reminder and the header button. */
export function useSalesStatus() {
  return useQuery({ queryKey: salesKeys.status, queryFn: () => salesService.getStatus() })
}
