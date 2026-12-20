import { useQuery } from '@tanstack/vue-query'
import { computed } from 'vue'

import { purchasingKeys, SUPPLIER_OPTIONS_STALE_MS } from '../constants'
import { supplierService } from '../service'
import type { SupplierOption } from '../types'

/** The suppliers of the filter of the list of purchases, the inactive ones included (Purchasing 18 §8.4, D5). */
export function useSupplierOptions() {
  const query = useQuery({
    queryKey: purchasingKeys.supplierOptions(),
    queryFn: () => supplierService.listSupplierOptions(),
    staleTime: SUPPLIER_OPTIONS_STALE_MS,
    refetchOnWindowFocus: false,
    retry: false,
  })
  const options = computed<SupplierOption[]>(() => query.data.value?.options ?? [])
  return { query, options, failed: computed(() => query.isError.value) }
}
