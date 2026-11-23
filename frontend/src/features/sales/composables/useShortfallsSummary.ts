import { useQuery } from '@tanstack/vue-query'

import { salesKeys } from '../constants'
import { salesService } from '../service'

/** The four cards of the shortfalls page. */
export function useShortfallsSummary() {
  return useQuery({ queryKey: salesKeys.shortfallsSummary, queryFn: () => salesService.getShortfallsSummary() })
}
