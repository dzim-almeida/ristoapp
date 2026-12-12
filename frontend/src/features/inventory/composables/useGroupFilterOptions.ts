import { useQuery } from '@tanstack/vue-query'

import { CATEGORY_OPTIONS_STALE_MS, inventoryKeys } from '../constants'
import { inventoryService } from '../service'

/**
 * The groups with their item count, for the group filter of the item list (Inventory 49 D3):
 * `GET /groups/options` has no count, and a company has at most 11 groups, so one page holds them.
 */
export function useGroupFilterOptions() {
  return useQuery({
    queryKey: inventoryKeys.groupFilterOptions,
    queryFn: () => inventoryService.listGroupFilterOptions(),
    staleTime: CATEGORY_OPTIONS_STALE_MS,
  })
}
