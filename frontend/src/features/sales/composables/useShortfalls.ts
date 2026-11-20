import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { salesKeys } from '../constants'
import { salesService } from '../service'
import type { ShortfallsFilters } from '../types'

/** The pending shortfalls per item (Sales 07): 20 a page, the current rows kept while paging. */
export function useShortfalls(filters: Ref<ShortfallsFilters>) {
  return useQuery({
    queryKey: computed(() => salesKeys.shortfalls(filters.value)),
    queryFn: () => salesService.listShortfalls(filters.value),
    placeholderData: keepPreviousData,
  })
}
