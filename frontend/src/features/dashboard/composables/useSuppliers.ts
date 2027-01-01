import { computed, type Ref } from 'vue'

import { LIST_PAGE_SIZE } from '../constants'
import { apiSort, type ListFilters } from '../schemas/list-filters.schema'
import { dashboardService } from '../service'
import type { PeriodChoice } from '../types'
import { useListPage } from './useListPage'

/** A page of the suppliers of the period. */
export function useSuppliers(period: Ref<PeriodChoice | null>, filters: Ref<ListFilters>) {
  return useListPage({
    route: 'suppliers',
    period,
    filters: computed(() => {
      const { search, sort, page } = filters.value
      return { search, sort: apiSort('suppliers', sort), page, pageSize: LIST_PAGE_SIZE }
    }),
    load: dashboardService.getSuppliers,
  })
}
