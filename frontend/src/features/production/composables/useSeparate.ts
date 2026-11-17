// Separating (Production 09 §9.1): one call per read (V1, D1) and "Desfazer", which gives the
// portion back intact. The stock and the orders reload after each one (§8).
import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { toApiError, type ApiError } from '@/shared/api/errors'

import { productionKeys, separationKeys } from '../constants'
import type { Lot, SeparatePayload, SeparationResult } from '../types'
import { useDeclaredOperator } from './useDeclaredOperator'
import { useProductionApi } from './useProductionApi'

export type SeparateOutcome = { result: SeparationResult } | { error: ApiError }

export function useSeparate() {
  const { api, key } = useProductionApi()
  const queryClient = useQueryClient()
  // On the device every read and undo carries the cook declared in the dialog (decision 50)
  const declared = useDeclaredOperator()
  const mutation = useMutation({ mutationFn: (run: () => Promise<unknown>) => run(), gcTime: 0 })

  function reload(): void {
    void queryClient.invalidateQueries({ queryKey: key(['inventory']) })
    void queryClient.invalidateQueries({ queryKey: key(productionKeys.all) })
  }

  async function separate(payload: SeparatePayload): Promise<SeparateOutcome> {
    try {
      const result = (await mutation.mutateAsync(() => {
        const operator = declared()
        return operator ? api.separate(payload, operator) : api.separate(payload)
      })) as SeparationResult
      reload()
      return { result }
    } catch (error) {
      // A refusal usually means someone else changed the stock meanwhile (final verification V5)
      reload()
      return { error: toApiError(error) }
    } finally {
      mutation.reset()
    }
  }

  /** "Desfazer": the portion goes back intact (POST /separations/returns). */
  async function undo(lotId: string, portionId: string): Promise<{ lot: Lot | null } | { error: ApiError }> {
    try {
      const payload = { lot_id: lotId, portions: [{ portion_id: portionId, outcome: 'intact' as const }] }
      const operator = declared()
      const result = operator ? await api.returnSeparated(payload, operator) : await api.returnSeparated(payload)
      reload()
      return { lot: result.lot }
    } catch (error) {
      return { error: toApiError(error) }
    }
  }

  return { separate, undo, pending: computed(() => mutation.isPending.value) }
}

/** The lot typed (code with the year prefix, decision 60) or read without a portion (the lot QR). */
export function useLotLookup() {
  const { api } = useProductionApi()
  async function find(by: { code: string } | { id: string }): Promise<{ lot: Lot } | { error: ApiError }> {
    try {
      const lot = 'code' in by ? await api.getLotByCode(by.code) : await api.getLot(by.id)
      return { lot }
    } catch (error) {
      return { error: toApiError(error) }
    }
  }
  return { find }
}

/** Semi-prepared items with "Sem lote" balance still stored (decision 63; Production 12), for
 * the third tab; `loaded` tells an empty list from one still on its way. */
export function useUnlottedItems(enabled: Ref<boolean>) {
  const { api, key } = useProductionApi()
  const query = useQuery({
    queryKey: key(separationKeys.unlottedItems('')),
    queryFn: () => api.searchUnlottedItems(''),
    enabled,
  })
  return { items: computed(() => query.data.value ?? []), loaded: computed(() => query.isSuccess.value) }
}
