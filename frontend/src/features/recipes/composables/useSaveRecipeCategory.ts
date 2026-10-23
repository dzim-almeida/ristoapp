import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed } from 'vue'

import { recipeKeys } from '../constants'
import { recipesService } from '../service'
import type { RecipeCategory } from '../types'

/**
 * Creation or renaming of a recipe category. Every write reloads the whole recipes feature
 * (D3): the list, the select options and the category names on the dashboard. The errors are
 * handled by whoever calls (RecipeCategoryFormDialog).
 */
export function useSaveRecipeCategory() {
  const queryClient = useQueryClient()
  const mutation = useMutation({
    mutationFn: ({ categoryId, name }: { categoryId: string | null; name: string }) =>
      categoryId ? recipesService.renameCategory(categoryId, name) : recipesService.createCategory(name),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: recipeKeys.all }),
    gcTime: 0,
  })

  return {
    save: (categoryId: string | null, name: string): Promise<RecipeCategory> => mutation.mutateAsync({ categoryId, name }),
    pending: computed(() => mutation.isPending.value),
    reset: () => mutation.reset(),
  }
}
