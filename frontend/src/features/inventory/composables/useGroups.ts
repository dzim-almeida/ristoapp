import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { inventoryKeys } from '../constants'
import { inventoryService } from '../service'
import type { GroupFilters } from '../types'

/** Page of the group list; keeps the current rows while the next ones load. */
export function useGroups(filters: Ref<GroupFilters>) {
  return useQuery({
    queryKey: computed(() => inventoryKeys.groups(filters.value)),
    queryFn: () => inventoryService.listGroups(filters.value),
    placeholderData: keepPreviousData,
  })
}
