import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { inventoryKeys } from '../constants'
import { inventoryService } from '../service'

import { isItemId } from './useItem'

/**
 * The item of the cook's detail: name, unit, category and kind (Inventory 41 §9). It is asked
 * only when `enabled` (the cook's view); the stock is never asked to the cook.
 */
export function useCookItem(itemId: Ref<string>, enabled: Ref<boolean>) {
  return useQuery({
    queryKey: computed(() => [...inventoryKeys.item(itemId.value), 'cook'] as const),
    queryFn: () => inventoryService.getCookItem(itemId.value),
    enabled: computed(() => enabled.value && isItemId(itemId.value)),
  })
}
