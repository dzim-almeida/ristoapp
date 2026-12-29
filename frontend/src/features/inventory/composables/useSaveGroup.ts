import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed } from 'vue'

import { inventoryKeys } from '../constants'
import { inventoryService } from '../service'
import type { Group } from '../types'

/**
 * Creation or renaming of a group (Inventory 48 §8.4). Every write reloads the whole
 * inventory: the list, the counter, the detail and the names on the item list. The errors
 * are handled by whoever calls (GroupFormDialog).
 */
export function useSaveGroup() {
  const queryClient = useQueryClient()
  const mutation = useMutation({
    mutationFn: ({ groupId, name }: { groupId: string | null; name: string }) =>
      groupId ? inventoryService.renameGroup(groupId, name) : inventoryService.createGroup(name),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: inventoryKeys.all }),
    gcTime: 0,
  })

  return {
    save: (groupId: string | null, name: string): Promise<Group> => mutation.mutateAsync({ groupId, name }),
    pending: computed(() => mutation.isPending.value),
    reset: () => mutation.reset(),
  }
}
