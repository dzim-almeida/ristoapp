import { useQuery } from '@tanstack/vue-query'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'

/** Active groups for the "Todos os grupos" filter (GET /groups/options). */
export function useGroupOptions() {
  return useQuery({ queryKey: stockCountKeys.groupOptions, queryFn: () => stockCountService.listGroupOptions() })
}
