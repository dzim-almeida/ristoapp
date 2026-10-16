import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { movementsKeys } from '../constants'
import { movementsService } from '../service'
import type { Period } from '../types'

/** Cards of the period; the other filters do not apply (decision 27). */
export function useMovementsSummary(period: Ref<Period>) {
  return useQuery({
    queryKey: computed(() => movementsKeys.summary(period.value)),
    queryFn: () => movementsService.getSummary(period.value),
  })
}
