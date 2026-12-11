import { useQuery } from '@tanstack/vue-query'
import type { Ref } from 'vue'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'

/** Options of the "Responsável" filter; only the admin asks (the stockist would get 403, D8). */
export function useResponsibles(enabled: Ref<boolean>) {
  return useQuery({ queryKey: stockCountKeys.responsibles, queryFn: () => stockCountService.listResponsibles(), enabled })
}
