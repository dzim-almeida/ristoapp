import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { recipeKeys } from '../constants'
import { recipesService } from '../service'
import type { RecipeCategoryFilters } from '../types'

/** Page of the category list; keeps the current rows while the next ones load. */
export function useRecipeCategories(filters: Ref<RecipeCategoryFilters>) {
  return useQuery({
    queryKey: computed(() => recipeKeys.categories(filters.value)),
    queryFn: () => recipesService.listCategories(filters.value),
    placeholderData: keepPreviousData,
  })
}
