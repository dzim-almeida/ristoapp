// "Devolver ao estoque" (Production 09 §9.3, decision 80): intact portions go back as they are;
// a portion used in part leaves a leftover with a new label ("Etiqueta pendente").
import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { toApiError, type ApiError } from '@/shared/api/errors'

import { lotKeys, productionKeys } from '../constants'
import { productionService } from '../service'
import type { ReturnPayload, ReturnResult } from '../types'

/** The lot of a separated entry: its separated portions are what goes back. */
export function useLotForReturn(lotId: Ref<string | null>, open: Ref<boolean>) {
  return useQuery({
    queryKey: computed(() => lotKeys.lot(lotId.value ?? '')),
    queryFn: () => productionService.getLot(lotId.value!),
    enabled: computed(() => open.value && lotId.value !== null),
  })
}

export function useReturnSeparated() {
  const queryClient = useQueryClient()
  const mutation = useMutation({ mutationFn: (payload: ReturnPayload) => productionService.returnSeparated(payload), gcTime: 0 })

  async function returnSeparated(payload: ReturnPayload): Promise<{ result: ReturnResult } | { error: ApiError }> {
    try {
      const result = await mutation.mutateAsync(payload)
      void queryClient.invalidateQueries({ queryKey: ['inventory'] })
      void queryClient.invalidateQueries({ queryKey: productionKeys.all })
      return { result }
    } catch (error) {
      return { error: toApiError(error) }
    } finally {
      mutation.reset()
    }
  }

  return { returnSeparated, pending: computed(() => mutation.isPending.value) }
}
