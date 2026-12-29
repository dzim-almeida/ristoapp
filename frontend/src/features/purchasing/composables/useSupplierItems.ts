import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { purchasingKeys } from '../constants'
import { supplierService } from '../service'

/** One page of the links of the supplier; a snapshot like the supplier itself (Purchasing 03 D3, 04 D9). */
export function useSupplierItems(supplierId: Ref<string>, page: Ref<number>) {
  return useQuery({
    queryKey: computed(() => purchasingKeys.supplierItems(supplierId.value, page.value)),
    queryFn: () => supplierService.listSupplierItems(supplierId.value, page.value),
    placeholderData: keepPreviousData,
    refetchOnWindowFocus: false,
    retry: false,
  })
}
