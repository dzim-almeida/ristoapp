import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { movementsKeys } from '../constants'
import { movementsService } from '../service'

/**
 * A page of "Minhas movimentações" (Inventory 34 §9). The key sits under ['inventory', 'movements']:
 * a reading, a return or a loss reloads it with the other stock screens.
 */
export function useMyMovements(page: Ref<number>) {
  return useQuery({
    queryKey: computed(() => movementsKeys.mine(page.value)),
    queryFn: () => movementsService.listMyMovements(page.value),
    placeholderData: keepPreviousData,
  })
}
