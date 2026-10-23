import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { recipeKeys } from '../constants'
import { recipesService } from '../service'
import type { RecipesFilters } from '../types'

/** Page of the recipe list; keeps the current rows (busy) until the next ones arrive. */
export function useRecipes(filters: Ref<RecipesFilters>) {
  return useQuery({
    queryKey: computed(() => recipeKeys.list(filters.value)),
    queryFn: () => recipesService.listRecipes(filters.value),
    placeholderData: keepPreviousData,
  })
}
