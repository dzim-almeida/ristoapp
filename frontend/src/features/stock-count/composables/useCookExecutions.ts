import { useQuery } from '@tanstack/vue-query'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'

/** The counts with a card of the cook (Stock-Count 57 §7): the server keeps only his. Read again when he returns to the screen. */
export function useCookExecutions() {
  return useQuery({
    queryKey: stockCountKeys.cookExecutions,
    queryFn: () => stockCountService.listCookExecutions(),
    refetchOnWindowFocus: true,
  })
}
