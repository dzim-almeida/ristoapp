import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { recipeKeys } from '../constants'
import { useRecipesApi } from './useRecipesApi'
import type { RecipesFilters } from '../types'

/** Page of the recipe list; keeps the current rows (busy) until the next ones arrive. */
export function useRecipes(filters: Ref<RecipesFilters>) {
  const { reader, scope } = useRecipesApi()
  return useQuery({
    queryKey: computed(() => [...scope, ...recipeKeys.list(filters.value)]),
    queryFn: () => reader.listRecipes(filters.value),
    placeholderData: keepPreviousData,
  })
}
