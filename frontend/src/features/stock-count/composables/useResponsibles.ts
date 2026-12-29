import { useQuery } from '@tanstack/vue-query'
import type { Ref } from 'vue'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'

/**
 * The members who can be responsible (GET /stock-count/responsibles, admin only: the stockist would
 * get 403, D8). The count's responsible is an admin or a stockist; the cook is a card responsible
 * only (remodeling decision 189), so he is left out unless the caller asks for him (Stock-Count 55,
 * the cards). One cache key serves both forms.
 */
export function useResponsibles(enabled: Ref<boolean>, options: { withCooks?: boolean } = {}) {
  return useQuery({
    queryKey: stockCountKeys.responsibles,
    queryFn: () => stockCountService.listResponsibles(),
    enabled,
    select: (rows) => (options.withCooks ? rows : rows.filter((row) => row.role !== 'cook')),
  })
}
