// "Devolver ao estoque" (Production 09 §9.3, decision 80): intact portions go back as they are;
// a portion used in part leaves a leftover with a new label ("Etiqueta pendente").
import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { toApiError, type ApiError } from '@/shared/api/errors'

import { lotKeys, productionKeys } from '../constants'
import type { OperatorIdentity, ReturnPayload, ReturnResult } from '../types'
import { useProductionApi } from './useProductionApi'

/** The lot of a separated entry: its separated portions are what goes back. */
export function useLotForReturn(lotId: Ref<string | null>, open: Ref<boolean>) {
  const { api, key } = useProductionApi()
  return useQuery({
    queryKey: computed(() => key(lotKeys.lot(lotId.value ?? ''))),
    queryFn: () => api.getLot(lotId.value!),
    enabled: computed(() => open.value && lotId.value !== null),
  })
}

export function useReturnSeparated() {
  const { api, key } = useProductionApi()
  const queryClient = useQueryClient()
  const mutation = useMutation({
    mutationFn: ({ payload, operator }: { payload: ReturnPayload; operator?: OperatorIdentity }) =>
      operator ? api.returnSeparated(payload, operator) : api.returnSeparated(payload),
    gcTime: 0,
  })

  /** The operator: the cook declared in the dialog, on the device (decision 50). */
  async function returnSeparated(payload: ReturnPayload, operator?: OperatorIdentity): Promise<{ result: ReturnResult } | { error: ApiError }> {
    try {
      const result = await mutation.mutateAsync({ payload, operator })
      void queryClient.invalidateQueries({ queryKey: key(['inventory']) })
      void queryClient.invalidateQueries({ queryKey: key(productionKeys.all) })
      return { result }
    } catch (error) {
      return { error: toApiError(error) }
    } finally {
      mutation.reset()
    }
  }

  return { returnSeparated, pending: computed(() => mutation.isPending.value) }
}
