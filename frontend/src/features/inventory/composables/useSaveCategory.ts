import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed } from 'vue'

import { inventoryKeys } from '../constants'
import { inventoryService } from '../service'
import type { Category } from '../types'

/**
 * Creation or renaming of a category (Inventory 06 §9.4). Every write reloads the whole
 * inventory: the list, the select options, the "Categorias ativas" card and the names on
 * the item list. The errors are handled by whoever calls (CategoryFormDialog).
 */
export function useSaveCategory() {
  const queryClient = useQueryClient()
  const mutation = useMutation({
    mutationFn: ({ categoryId, name }: { categoryId: string | null; name: string }) =>
      categoryId ? inventoryService.renameCategory(categoryId, name) : inventoryService.createCategory(name),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: inventoryKeys.all }),
    gcTime: 0,
  })

  return {
    save: (categoryId: string | null, name: string): Promise<Category> =>
      mutation.mutateAsync({ categoryId, name }),
    pending: computed(() => mutation.isPending.value),
    reset: () => mutation.reset(),
  }
}
