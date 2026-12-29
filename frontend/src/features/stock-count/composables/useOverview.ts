import { useQuery } from '@tanstack/vue-query'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'

/** The four cards of the overview. */
export function useOverview() {
  return useQuery({ queryKey: stockCountKeys.overview, queryFn: () => stockCountService.getOverview() })
}
