import { computed, type Ref } from 'vue'

import { LIST_PAGE_SIZE } from '../constants'
import { apiSort, type ListFilters } from '../schemas/list-filters.schema'
import { dashboardService } from '../service'
import type { PeriodChoice } from '../types'
import { useListPage } from './useListPage'

/** A page of the items whose price changed. */
export function usePrices(period: Ref<PeriodChoice | null>, filters: Ref<ListFilters>) {
  return useListPage({
    route: 'prices',
    period,
    filters: computed(() => {
      const { search, sort, page, direction } = filters.value
      return { search, sort: apiSort('prices', sort), page, pageSize: LIST_PAGE_SIZE, direction: direction ?? undefined }
    }),
    load: dashboardService.getPrices,
  })
}
