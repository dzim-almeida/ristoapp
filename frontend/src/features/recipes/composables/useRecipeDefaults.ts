import { useQuery } from '@tanstack/vue-query'

import { recipeKeys } from '../constants'
import { recipesService } from '../service'

/**
 * The suggestions of a new recipe (Tech-spec 18): the default markup of the restaurant.
 * Only a suggestion: a failure leaves the fixed default, without an alert (D1).
 */
export function useRecipeDefaults() {
  return useQuery({ queryKey: recipeKeys.defaults, queryFn: () => recipesService.getDefaults(), retry: false })
}
