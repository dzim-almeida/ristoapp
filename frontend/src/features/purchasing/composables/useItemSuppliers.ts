import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { purchasingKeys } from '../constants'
import { purchaseService } from '../service'

/** The suppliers of an item, read when its line opens (Purchasing 06 D6); only the active ones are offered. */
export function useItemSuppliers(itemId: Ref<string>, enabled: Ref<boolean>) {
  const query = useQuery({
    queryKey: computed(() => purchasingKeys.itemSuppliers(itemId.value)),
    queryFn: () => purchaseService.listItemSuppliers(itemId.value),
    enabled,
    retry: false,
  })
  return { query, active: computed(() => (query.data.value ?? []).filter((each) => each.supplier.is_active)) }
}
