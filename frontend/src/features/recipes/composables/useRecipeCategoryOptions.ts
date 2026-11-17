import { useQuery } from '@tanstack/vue-query'

import { CATEGORY_OPTIONS_STALE_MS, recipeKeys } from '../constants'
import { useRecipesApi } from './useRecipesApi'

/** Active categories by name, for the dashboard filter and the recipe form (Tech-specs 06, 07). */
export function useRecipeCategoryOptions() {
  const { reader, scope } = useRecipesApi()
  return useQuery({
    queryKey: [...scope, ...recipeKeys.categoryOptions],
    queryFn: () => reader.listCategoryOptions(),
    staleTime: CATEGORY_OPTIONS_STALE_MS,
  })
}
