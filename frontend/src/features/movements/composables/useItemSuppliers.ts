import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { movementsKeys } from '../constants'
import { movementsService } from '../service'
import type { EntrySupplier } from '../types'

/**
 * The suppliers of the chosen item for the Entrada (Transactions 23 §8.3): only the active ones can be
 * chosen. staleTime and gcTime 0, as the item of the drawer: the price of an older opening is never shown.
 */
export function useItemSuppliers(itemId: Ref<string | null>, enabled: Ref<boolean>) {
  const query = useQuery({
    queryKey: computed(() => movementsKeys.itemSuppliers(itemId.value ?? '')),
    queryFn: () => movementsService.listItemSuppliers(itemId.value as string),
    enabled: computed(() => enabled.value && itemId.value !== null),
    retry: false,
    staleTime: 0,
    gcTime: 0,
  })
  const active = computed<EntrySupplier[]>(() => (query.data.value ?? []).filter((row) => row.supplier.is_active))
  return { query, active }
}
