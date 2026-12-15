import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { inventoryKeys } from '../constants'
import { inventoryService } from '../service'
import { isItemId } from './useItem'

/** Page of the item history; the page lives in the screen, not in the URL (D6). */
export function useItemHistory(itemId: Ref<string>, page: Ref<number>, enabled: Ref<boolean> = computed(() => true)) {
  return useQuery({
    queryKey: computed(() => inventoryKeys.history(itemId.value, page.value)),
    queryFn: () => inventoryService.getItemHistory(itemId.value, page.value),
    // Admin and stockist only: the cook never asks the history (Inventory 41 §9)
    enabled: computed(() => isItemId(itemId.value) && enabled.value),
    placeholderData: (previous) => previous,
  })
}
