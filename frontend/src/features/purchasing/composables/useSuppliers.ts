import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { purchasingKeys } from '../constants'
import { supplierService } from '../service'
import type { SupplierFilters } from '../types'

/** Page of the supplier list; keeps the current rows while the next ones load. */
export function useSuppliers(filters: Ref<SupplierFilters>) {
  return useQuery({
    queryKey: computed(() => purchasingKeys.suppliers(filters.value)),
    queryFn: () => supplierService.listSuppliers(filters.value),
    placeholderData: keepPreviousData,
  })
}
