import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { movementsKeys } from '../constants'
import { movementsService } from '../service'
import type { MovementsQuery } from '../types'

/** Page of the history. keepPreviousData: paging keeps the current rows until the new ones arrive. */
export function useMovements(query: Ref<MovementsQuery>) {
  return useQuery({
    queryKey: computed(() => movementsKeys.list(query.value)),
    queryFn: () => movementsService.listMovements(query.value),
    placeholderData: keepPreviousData,
  })
}
