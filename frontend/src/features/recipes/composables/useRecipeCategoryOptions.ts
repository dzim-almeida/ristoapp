import { useQuery } from '@tanstack/vue-query'
import { computed, toValue, type MaybeRefOrGetter } from 'vue'

import { CATEGORY_OPTIONS_STALE_MS, recipeKeys } from '../constants'
import type { RecipeGroup } from '../types'
import { useRecipesApi } from './useRecipesApi'

/**
 * Active categories by name, for the dashboard filter and the recipe form (Tech-specs 06, 07).
 * With a group, only the ones linked to it: the tab, or the group of the type of the recipe
 * (Tech-spec 21 §6.2). The device keeps the list without group (Tech-spec 20 decision 23).
 */
export function useRecipeCategoryOptions(group?: MaybeRefOrGetter<RecipeGroup | undefined>, enabled: MaybeRefOrGetter<boolean> = true) {
  const { reader, scope, device } = useRecipesApi()
  const chosen = computed(() => (device ? undefined : toValue(group)))
  return useQuery({
    queryKey: computed(() => [...scope, ...recipeKeys.categoryOptions, chosen.value ?? 'all']),
    queryFn: () => (device ? reader.listCategoryOptions() : reader.listCategoryOptions(chosen.value)),
    enabled: computed(() => toValue(enabled)),
    staleTime: CATEGORY_OPTIONS_STALE_MS,
  })
}
