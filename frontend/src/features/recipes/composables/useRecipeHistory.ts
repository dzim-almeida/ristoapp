import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { recipeKeys } from '../constants'
import { recipesService } from '../service'

/** Page of the recipe history; the page lives in the screen, not in the URL (as Inventory 08 D6). */
export function useRecipeHistory(recipeId: Ref<string>, page: Ref<number>, enabled: Ref<boolean>) {
  return useQuery({
    queryKey: computed(() => recipeKeys.history(recipeId.value, page.value)),
    queryFn: () => recipesService.getHistory(recipeId.value, page.value),
    // Admin and stockist only: the entries have values in R$ (Tech-spec 32 §5)
    enabled,
    // The page before, never the history of another recipe
    placeholderData: (previous, query) => (query?.queryKey[2] === recipeId.value ? previous : undefined),
  })
}
