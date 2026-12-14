import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { inventoryKeys } from '../constants'
import { inventoryService } from '../service'

/**
 * Categories (active and inactive) offered by "Vincular existente" (Inventory 48 §9.4).
 * `enabled` follows the dialog: nothing is asked while it is closed or on the other tab.
 */
export function useLinkableCategories(search: Ref<string>, enabled: Ref<boolean>) {
  return useQuery({
    queryKey: computed(() => inventoryKeys.linkableCategories(search.value)),
    queryFn: () => inventoryService.listLinkableCategories(search.value),
    placeholderData: keepPreviousData,
    enabled,
  })
}
