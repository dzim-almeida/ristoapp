import { useQuery } from '@tanstack/vue-query'
import { computed } from 'vue'

import { useAuthStore } from '@/features/auth/store'

import { COUNT_OVERVIEW_STALE_MS, inventoryKeys } from '../constants'
import { inventoryService } from '../service'

/**
 * When the last complete count was validated, for the banner of the overview (Inventory 32 §10.2):
 * admin and stockist read it; the cook never calls (403). Any failure stays silent (D3).
 */
export function useCountOverview() {
  const auth = useAuthStore()
  const canSee = computed(() => auth.hasRole('admin', 'stockist'))

  const query = useQuery({
    queryKey: inventoryKeys.countOverview(),
    queryFn: () => inventoryService.getCountOverview(),
    enabled: canSee,
    retry: false,
    staleTime: COUNT_OVERVIEW_STALE_MS,
  })

  /** undefined while loading, on an error or for the cook; null when no complete count yet. */
  const lastCompleteCountAt = computed<string | null | undefined>(() =>
    canSee.value && !query.isError.value ? query.data.value?.last_complete_count_at : undefined,
  )

  return { lastCompleteCountAt }
}
