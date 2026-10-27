import { useQuery } from '@tanstack/vue-query'

import { CATEGORY_OPTIONS_STALE_MS, recipeKeys } from '../constants'
import { recipesService } from '../service'

/** Active categories by name, for the dashboard filter and the recipe form (Tech-specs 06, 07). */
export function useRecipeCategoryOptions() {
  return useQuery({
    queryKey: recipeKeys.categoryOptions,
    queryFn: () => recipesService.listCategoryOptions(),
    staleTime: CATEGORY_OPTIONS_STALE_MS,
  })
}
