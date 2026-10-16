import { useQuery } from '@tanstack/vue-query'

import { movementsKeys } from '../constants'
import { movementsService } from '../service'

/** Active categories for the category filter, from the API (no import from features/inventory). */
export function useCategoryOptions() {
  return useQuery({ queryKey: movementsKeys.categoryOptions, queryFn: () => movementsService.listCategoryOptions() })
}
