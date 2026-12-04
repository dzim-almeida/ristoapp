// "Validade a revisar" (Production 21 §9.2): admin only. Marking one as seen takes it out of the
// cache; a 404 (seen by someone else) reloads the list.
import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { productionKeys } from '../constants'
import type { ExpiryAlert } from '../types'
import { useProductionApi } from './useProductionApi'

/** Why a card could not be marked: null when it worked. */
export type SeenResult = string | null

export function useExpiryAlerts(enabled: Ref<boolean>) {
  const { api, key } = useProductionApi()
  const queryClient = useQueryClient()
  const queryKey = key(productionKeys.expiryAlerts)
  const query = useQuery({ queryKey, queryFn: () => api.listExpiryAlerts(), enabled })

  const seen = useMutation({ mutationFn: (useId: string) => api.markExpiryAlertSeen(useId) })

  async function markSeen(useId: string): Promise<SeenResult> {
    try {
      await seen.mutateAsync(useId)
      queryClient.setQueryData<ExpiryAlert[]>(queryKey, (alerts) => alerts?.filter((alert) => alert.use_id !== useId))
      return null
    } catch (error) {
      if (toApiError(error).code === 'EXPIRY_ALERT_NOT_FOUND') {
        void queryClient.invalidateQueries({ queryKey })
        return 'Este aviso já foi marcado como visto.'
      }
      return 'Não foi possível marcar o aviso. Tente de novo.'
    }
  }

  return {
    alerts: computed(() => (enabled.value ? (query.data.value ?? []) : [])),
    markSeen,
    pending: computed(() => seen.isPending.value),
  }
}
