// The readings of a lot (Production 21 D6): the newest one of each label is its "Última leitura".
// The app only: the device has no such route (Operational 10 reads through the batch). The reversal
// of a reading is the admin's (Production 23, decision 152).
import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { toApiError, type ApiError } from '@/shared/api/errors'

import { lotKeys, productionKeys } from '../constants'
import type { LabelUse, ReverseReadingPayload } from '../types'
import { useProductionApi } from './useProductionApi'

/** The newest reading of each portion number. */
export function lastUseByPortion(uses: LabelUse[]): Map<number, LabelUse> {
  const last = new Map<number, LabelUse>()
  for (const use of uses) {
    const current = last.get(use.portion_number)
    if (!current || new Date(use.used_at) > new Date(current.used_at)) last.set(use.portion_number, use)
  }
  return last
}

export function useLotLabelUses(lotId: Ref<string>, enabled: Ref<boolean>) {
  const { api, key, device } = useProductionApi()
  const query = useQuery({
    queryKey: computed(() => key(lotKeys.labelUses(lotId.value))),
    queryFn: () => api.listLotLabelUses(lotId.value),
    enabled: computed(() => enabled.value && !device),
  })
  return { lastUses: computed(() => lastUseByPortion(query.data.value ?? [])), refetch: () => query.refetch() }
}

/** "Estornar leitura" (admin): the label goes back to stock and the baixa is undone (decision 152). */
export function useReverseReading() {
  const { api, key } = useProductionApi()
  const queryClient = useQueryClient()
  const mutation = useMutation({
    mutationFn: ({ useId, payload }: { useId: string; payload: ReverseReadingPayload }) => api.reverseReading(useId, payload),
    gcTime: 0,
  })

  /** The reversed reading, or the refusal (INVALID_PASSWORD, LABEL_REVERSAL_NOT_ALLOWED, ...). */
  async function reverse(useId: string, payload: ReverseReadingPayload): Promise<{ use: LabelUse } | { error: ApiError }> {
    try {
      const use = await mutation.mutateAsync({ useId, payload })
      void queryClient.invalidateQueries({ queryKey: key(['inventory']) })
      void queryClient.invalidateQueries({ queryKey: key(productionKeys.all) })
      void queryClient.invalidateQueries({ queryKey: key(lotKeys.labelUses(use.lot.id)) })
      void queryClient.invalidateQueries({ queryKey: key(lotKeys.labels(use.lot.id)) })
      return { use }
    } catch (error) {
      return { error: toApiError(error) }
    } finally {
      mutation.reset()
    }
  }

  return { reverse, pending: computed(() => mutation.isPending.value) }
}
