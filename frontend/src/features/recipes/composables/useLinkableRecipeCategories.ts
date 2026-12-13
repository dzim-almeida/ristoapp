import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { recipeKeys } from '../constants'
import { recipesService } from '../service'
import type { RecipeGroup } from '../types'

/** Active categories that are not in the group yet, for "Vincular existente"; only with the dialog open. */
export function useLinkableRecipeCategories(group: Ref<RecipeGroup>, search: Ref<string>, enabled: Ref<boolean>) {
  return useQuery({
    queryKey: computed(() => recipeKeys.linkable(group.value, search.value.trim())),
    queryFn: () => recipesService.listLinkableCategories(group.value, search.value),
    enabled,
    placeholderData: keepPreviousData,
  })
}
