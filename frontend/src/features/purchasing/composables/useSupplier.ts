import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { purchasingKeys } from '../constants'
import { supplierService } from '../service'

/**
 * The supplier of the edit page. A snapshot, on purpose (Purchasing 03 §8.4, D3): its `updated_at` is the token
 * of the save, so nothing refetches it behind what the user typed; it is read again on "Recarregar" and after a save.
 */
export function useSupplier(supplierId: Ref<string>) {
  return useQuery({
    queryKey: computed(() => purchasingKeys.supplier(supplierId.value)),
    queryFn: () => supplierService.getSupplier(supplierId.value),
    staleTime: Infinity,
    refetchOnWindowFocus: false,
    retry: false,
  })
}
