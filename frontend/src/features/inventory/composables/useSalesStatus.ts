import { useQuery } from '@tanstack/vue-query'
import { computed } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import type { StaleBalanceState } from '@/shared/components'

import { SALES_STATUS_KEY, SALES_STATUS_STALE_MS } from '../constants'
import { inventoryService } from '../service'

/**
 * When the sales were last posted, for the stale balance notice (Inventory 26 §9.1; decision 31):
 * admin and stockist read it; the cook and the kitchen device never call (they would get 403).
 * Any failure stays silent: the notice is a complement, never a stock error (D3).
 */
export function useSalesStatus() {
  const auth = useAuthStore()
  const canSee = computed(() => auth.hasRole('admin', 'stockist'))

  const query = useQuery({
    queryKey: SALES_STATUS_KEY,
    queryFn: () => inventoryService.getSalesStatus(),
    enabled: canSee,
    retry: false,
    staleTime: SALES_STATUS_STALE_MS,
    refetchOnWindowFocus: true,
  })

  const state = computed<StaleBalanceState | null>(() => {
    const data = canSee.value && !query.isError.value ? query.data.value : undefined
    return data ? { postedUntil: data.posted_until, daysBehind: data.days_behind, overdue: data.overdue } : null
  })

  return {
    state,
    showMarker: computed(() => canSee.value && state.value !== null),
    // The reminder itself decides whether it renders (UI 14 D2)
    showReminder: computed(() => auth.hasRole('admin') && state.value !== null),
  }
}
