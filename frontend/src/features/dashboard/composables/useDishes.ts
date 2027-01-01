import { computed, type Ref } from 'vue'

import { LIST_PAGE_SIZE } from '../constants'
import { apiSort, type ListFilters } from '../schemas/list-filters.schema'
import { dashboardService } from '../service'
import type { PeriodChoice } from '../types'
import { useListPage } from './useListPage'

/** A page of the dishes and of the items for resale that were sold. */
export function useDishes(period: Ref<PeriodChoice | null>, filters: Ref<ListFilters>) {
  return useListPage({
    route: 'dishes',
    period,
    filters: computed(() => {
      const { search, sort, page, outOfChart } = filters.value
      return { search, sort: apiSort('dishes', sort), page, pageSize: LIST_PAGE_SIZE, outOfChart }
    }),
    load: dashboardService.getDishes,
  })
}
