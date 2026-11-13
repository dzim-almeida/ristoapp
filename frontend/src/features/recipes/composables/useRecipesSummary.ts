import { useQuery } from '@tanstack/vue-query'
import type { Ref } from 'vue'

import { recipeKeys } from '../constants'
import { recipesService } from '../service'

/** Cards of the whole company: they do not change with the list filters (decision 32). */
export function useRecipesSummary(enabled: boolean | Ref<boolean> = true) {
  // The device has no summary route (Tech-spec 16): the cards are not shown there
  return useQuery({ queryKey: recipeKeys.summary, queryFn: () => recipesService.getSummary(), enabled })
}
