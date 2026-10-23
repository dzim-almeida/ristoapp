import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { inventoryKeys } from '../constants'
import { inventoryService } from '../service'
import type { ItemKind, RecipeByItem } from '../types'

/**
 * Recipe and theoretical cost of a semi-prepared item (Inventory 13 §6.3). A raw item has no
 * recipe: nothing is asked. A 404 is "no recipe" (the line and the link hide), not an error.
 */
export function useRecipeByItem(itemId: Ref<string>, kind: Ref<ItemKind | undefined>) {
  const query = useQuery({
    queryKey: computed(() => inventoryKeys.recipeByItem(itemId.value)),
    queryFn: async (): Promise<RecipeByItem | null> => {
      try {
        return await inventoryService.getRecipeByItem(itemId.value)
      } catch (error) {
        if (toApiError(error).status === 404) return null
        throw error
      }
    },
    enabled: computed(() => kind.value === 'semi_prepared'),
  })

  return { query, recipe: computed<RecipeByItem | null>(() => query.data.value ?? null) }
}
