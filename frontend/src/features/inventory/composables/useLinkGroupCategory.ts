import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed } from 'vue'

import { inventoryKeys } from '../constants'
import { inventoryService } from '../service'
import type { GroupDetail } from '../types'

type LinkInput = { groupId: string; name: string } | { groupId: string; categoryId: string }

/**
 * Creates a category and links it to a group, or links an existing one (Inventory 48 §9.4).
 * Reloads the whole inventory, as every write of this screen. The errors are handled by
 * whoever calls (LinkCategoryDialog).
 */
export function useLinkGroupCategory() {
  const queryClient = useQueryClient()
  const mutation = useMutation({
    mutationFn: (input: LinkInput): Promise<GroupDetail> =>
      'categoryId' in input
        ? inventoryService.linkCategory(input.groupId, input.categoryId)
        : inventoryService.createAndLinkCategory(input.groupId, input.name),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: inventoryKeys.all }),
    gcTime: 0,
  })

  return {
    createAndLink: (groupId: string, name: string) => mutation.mutateAsync({ groupId, name }),
    link: (groupId: string, categoryId: string) => mutation.mutateAsync({ groupId, categoryId }),
    pending: computed(() => mutation.isPending.value),
    reset: () => mutation.reset(),
  }
}
