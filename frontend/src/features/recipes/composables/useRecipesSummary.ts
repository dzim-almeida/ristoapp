import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { recipeKeys } from '../constants'
import { recipesService } from '../service'
import type { RecipeType } from '../types'

/**
 * Cards of a tab and the counts of both (Tech-spec 21 §6.2). They are the company's, by type:
 * they do not change with the search, the category, the status nor the health (decision 32).
 */
export function useRecipesSummary(type: Ref<RecipeType>, enabled: boolean | Ref<boolean> = true) {
  // The device has no summary route (Tech-spec 16): the cards are not shown there
  return useQuery({
    queryKey: computed(() => recipeKeys.summary(type.value)),
    queryFn: () => recipesService.getSummary(type.value),
    enabled,
  })
}
