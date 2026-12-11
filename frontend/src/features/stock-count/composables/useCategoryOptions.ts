import { useQuery } from '@tanstack/vue-query'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'

/** Categories of the filters (GET /inventory/categories/options). */
export function useCategoryOptions() {
  return useQuery({ queryKey: stockCountKeys.categoryOptions, queryFn: () => stockCountService.listCategoryOptions() })
}
