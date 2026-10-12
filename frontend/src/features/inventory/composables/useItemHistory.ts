import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { inventoryKeys } from '../constants'
import { inventoryService } from '../service'
import { isItemId } from './useItem'

/** Page of the item history; the page lives in the screen, not in the URL (D6). */
export function useItemHistory(itemId: Ref<string>, page: Ref<number>) {
  return useQuery({
    queryKey: computed(() => inventoryKeys.history(itemId.value, page.value)),
    queryFn: () => inventoryService.getItemHistory(itemId.value, page.value),
    enabled: computed(() => isItemId(itemId.value)),
    placeholderData: (previous) => previous,
  })
}
