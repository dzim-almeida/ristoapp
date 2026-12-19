import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { purchasingKeys } from '../constants'
import { purchaseService } from '../service'

/** The packages of a line that came from a suggestion; read when it opens (Purchasing 07 §8.4). */
export function useItemPackages(itemId: Ref<string>, enabled: Ref<boolean>) {
  return useQuery({
    queryKey: computed(() => purchasingKeys.itemPackages(itemId.value)),
    queryFn: () => purchaseService.getItemPackages(itemId.value),
    enabled,
    retry: false,
  })
}
