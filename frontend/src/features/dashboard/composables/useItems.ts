import { computed, type Ref } from 'vue'

import { LIST_PAGE_SIZE } from '../constants'
import { apiSort, type ListFilters } from '../schemas/list-filters.schema'
import { dashboardService } from '../service'
import type { PeriodChoice } from '../types'
import { useListPage } from './useListPage'

/** A page of the items of the period, or of one group; "Por grupo" does not need it. */
export function useItems(period: Ref<PeriodChoice | null>, filters: Ref<ListFilters>) {
  return useListPage({
    route: 'items',
    period,
    filters: computed(() => {
      const { search, sort, page, groupId } = filters.value
      return { search, sort: apiSort('items', sort), page, pageSize: LIST_PAGE_SIZE, groupId: groupId ?? undefined }
    }),
    load: dashboardService.getItems,
    enabled: computed(() => !filters.value.byGroup),
  })
}
