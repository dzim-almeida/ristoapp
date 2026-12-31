import { useQuery } from '@tanstack/vue-query'

import { salesKeys } from '../constants'
import { salesService } from '../service'

/** The days missing in what was posted (Sales 40). A failure only hides the block (Sales 41 §6). */
export function useMissingDays() {
  return useQuery({ queryKey: salesKeys.missingDays, queryFn: () => salesService.getMissingDays(), retry: false })
}
