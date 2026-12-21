import { useQuery } from '@tanstack/vue-query'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'

/** The item groups of the company for the partial count (GET /inventory/groups/options, decision 186). */
export function useItemGroupOptions() {
  return useQuery({ queryKey: stockCountKeys.itemGroupOptions, queryFn: () => stockCountService.listItemGroupOptions() })
}
