import { useQuery } from '@tanstack/vue-query'

import { CATEGORY_OPTIONS_STALE_MS, inventoryKeys } from '../constants'
import { inventoryService } from '../service'

/**
 * Every group of the company by name: the "N of 10 groups" counter and the limit
 * (Inventory 48 D3), and the group choices of the item screens (Inventory 49). The three
 * roles read it.
 */
export function useGroupOptions() {
  return useQuery({
    queryKey: inventoryKeys.groupOptions,
    queryFn: () => inventoryService.listGroupOptions(),
    staleTime: CATEGORY_OPTIONS_STALE_MS,
  })
}
