import { useQuery } from '@tanstack/vue-query'

import { recipeKeys } from '../constants'
import { recipesService } from '../service'

/** Cards of the whole company: they do not change with the list filters (decision 32). */
export function useRecipesSummary() {
  return useQuery({ queryKey: recipeKeys.summary, queryFn: () => recipesService.getSummary() })
}
