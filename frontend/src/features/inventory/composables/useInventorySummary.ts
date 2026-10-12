import { useQuery } from '@tanstack/vue-query'

import { inventoryKeys } from '../constants'
import { inventoryService } from '../service'

/** Numbers of the whole company: they do not change with the list filters (Inventory 03 §4.2). */
export function useInventorySummary() {
  return useQuery({ queryKey: inventoryKeys.summary, queryFn: () => inventoryService.getSummary() })
}
