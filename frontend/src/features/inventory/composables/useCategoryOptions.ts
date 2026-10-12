import { useQuery } from '@tanstack/vue-query'

import { CATEGORY_OPTIONS_STALE_MS, inventoryKeys } from '../constants'
import { inventoryService } from '../service'

/** Active categories by name, for the category filter and the item form (Inventory 07). */
export function useCategoryOptions() {
  return useQuery({
    queryKey: inventoryKeys.categoryOptions,
    queryFn: () => inventoryService.listCategoryOptions(),
    staleTime: CATEGORY_OPTIONS_STALE_MS,
  })
}
