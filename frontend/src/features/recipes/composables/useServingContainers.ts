import { useQuery } from '@tanstack/vue-query'

import { recipeKeys } from '../constants'
import { recipesService } from '../service'

/** Serving containers already used by the company, as suggestions (decision 24). */
export function useServingContainers() {
  return useQuery({
    queryKey: recipeKeys.servingContainers,
    queryFn: () => recipesService.listServingContainers(),
    staleTime: 60_000,
  })
}
