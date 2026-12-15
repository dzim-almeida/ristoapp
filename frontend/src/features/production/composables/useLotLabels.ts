// Printing the labels of a lot (Production 08 §9.3): the print is recorded first (decision 77,
// D2), then the browser prints one 60 x 40 mm page per label (UI-09).
import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, ref, type Ref } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import { toApiError } from '@/shared/api/errors'
import { useLabelPrint } from '@/shared/composables/useLabelPrint'

import { lotKeys } from '../constants'
import { lotLabels } from '@/shared/utils/lot-label'
import type { LotLabels, OperatorIdentity } from '../types'
import { useDeclaredOperator } from './useDeclaredOperator'
import { useProductionApi } from './useProductionApi'

/** The labels of a lot, read when needed (the leftover label after a return). */
export function useLotLabelsQuery(lotId: Ref<string>, enabled: Ref<boolean>) {
  const { api, key } = useProductionApi()
  return useQuery({
    queryKey: computed(() => key(lotKeys.labels(lotId.value))),
    queryFn: () => api.getLotLabels(lotId.value),
    enabled,
  })
}

export function useLotLabels(options: { origin?: string } = {}) {
  const { api, key, device } = useProductionApi()
  const queryClient = useQueryClient()
  const auth = useAuthStore()
  const printer = useLabelPrint()
  const error = ref<string | null>(null)

  const mutation = useMutation({
    mutationFn: ({ lotId, portionIds, operator }: { lotId: string; portionIds: string[]; operator?: OperatorIdentity }) =>
      operator ? api.registerLabelPrints(lotId, portionIds, operator) : api.registerLabelPrints(lotId, portionIds),
    gcTime: 0,
  })

  const declared = useDeclaredOperator()

  /**
   * Prints the given portions; without them, every printable label of the lot. On the device the
   * print carries who reprints (decision 50): the given cook, or the one declared in the dialog.
   */
  async function print(source: LotLabels, portionIds?: string[], operator: OperatorIdentity | undefined = declared()): Promise<boolean> {
    error.value = null
    const chosen = portionIds ?? source.labels.filter((label) => label.printable).map((label) => label.portion_id)
    if (chosen.length === 0) return false
    let recorded: LotLabels
    try {
      recorded = await mutation.mutateAsync({ lotId: source.lot_id, portionIds: chosen, operator })
    } catch (failure) {
      // LOT_EXPIRED, LOT_DEPLETED, PORTION_NOT_PRINTABLE: nothing is printed (§10)
      error.value = toApiError(failure).message
      return false
    } finally {
      mutation.reset()
    }
    queryClient.setQueryData(key(lotKeys.labels(source.lot_id)), recorded)
    void queryClient.invalidateQueries({ queryKey: key(['inventory']) })
    const labels = recorded.labels.filter((label) => chosen.includes(label.portion_id))
    // The device reads no user session (decision 34): no company name there
    const company = device ? '' : (auth.company?.trade_name ?? '')
    await printer.print(lotLabels(recorded, labels, company, options.origin ?? window.location.origin))
    return true
  }

  return {
    print,
    error,
    clearError: () => (error.value = null),
    busy: computed(() => mutation.isPending.value || printer.printing.value),
  }
}
