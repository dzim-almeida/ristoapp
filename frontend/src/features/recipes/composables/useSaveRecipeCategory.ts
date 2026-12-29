import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed } from 'vue'

import { recipeKeys } from '../constants'
import { recipesService } from '../service'
import type { RecipeCategory, RecipeGroup } from '../types'

/**
 * Creation (already linked to a group, Tech-spec 21 §9) or renaming of a recipe category. Every write reloads the whole recipes feature
 * (D3): the list, the select options and the category names on the dashboard. The errors are
 * handled by whoever calls (RecipeCategoryFormDialog).
 */
export function useSaveRecipeCategory() {
  const queryClient = useQueryClient()
  const mutation = useMutation({
    mutationFn: ({ categoryId, name, group }: { categoryId: string | null; name: string; group: RecipeGroup }) =>
      categoryId ? recipesService.renameCategory(categoryId, name) : recipesService.createCategory(name, group),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: recipeKeys.all }),
    gcTime: 0,
  })

  return {
    save: (categoryId: string | null, name: string, group: RecipeGroup): Promise<RecipeCategory> =>
      mutation.mutateAsync({ categoryId, name, group }),
    pending: computed(() => mutation.isPending.value),
    reset: () => mutation.reset(),
  }
}
