import { useQueries } from '@tanstack/vue-query'
import { computed } from 'vue'

import { recipeKeys } from '../constants'
import { RECIPE_GROUPS } from '../schemas/category.schema'
import { recipesService } from '../service'
import type { RecipeGroup } from '../types'

/**
 * How many categories each group holds, whatever the search and the status of the list: the
 * "N de 15" of the tabs and the limit (Tech-spec 21 §6.2). Two reads of one item each.
 */
export function useRecipeGroupCounts() {
  const results = useQueries({
    queries: RECIPE_GROUPS.map((group) => ({
      queryKey: [...recipeKeys.groupCounts, group],
      queryFn: () => recipesService.countGroupCategories(group),
    })),
  })

  /** null while a group is loading or failed: no limit is enforced on a guess. */
  const counts = computed<Record<RecipeGroup, number | null>>(() => ({
    dish: results.value[0]?.data ?? null,
    production: results.value[1]?.data ?? null,
  }))

  return { counts }
}
