import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'
import type { GroupsFilters } from '../types'

/** Page of the groups list. keepPreviousData: paging keeps the current rows until the new ones arrive. */
export function useGroups(filters: Ref<GroupsFilters>) {
  return useQuery({
    queryKey: computed(() => stockCountKeys.groups(filters.value)),
    queryFn: () => stockCountService.listGroups(filters.value),
    placeholderData: keepPreviousData,
  })
}
