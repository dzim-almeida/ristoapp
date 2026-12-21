import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { inventoryKeys } from '../constants'
import { inventoryService } from '../service'
import type { ItemSupplier } from '../types'

/**
 * The suppliers of an item (Inventory 56 §8.4). Always asked again when the page opens: the link and the
 * price also change in the supplier edit and with an Entrada, and a price of an old visit must not show (D10).
 */
export function useItemSuppliers(itemId: Ref<string>, enabled: Ref<boolean>) {
  const query = useQuery({
    queryKey: computed(() => inventoryKeys.itemSuppliers(itemId.value)),
    queryFn: () => inventoryService.listItemSuppliers(itemId.value),
    enabled,
    retry: false,
    staleTime: 0,
    gcTime: 0,
  })
  return { query, suppliers: computed<ItemSupplier[]>(() => query.data.value ?? []) }
}
