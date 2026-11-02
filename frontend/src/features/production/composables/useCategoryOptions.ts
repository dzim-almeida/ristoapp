import { useQuery } from '@tanstack/vue-query'

import { productionKeys } from '../constants'
import { productionService } from '../service'

/** Active recipe categories for the category filter, from the API. */
export function useCategoryOptions() {
  return useQuery({ queryKey: productionKeys.categoryOptions, queryFn: () => productionService.listCategoryOptions() })
}
