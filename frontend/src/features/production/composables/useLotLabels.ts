// Printing the labels of a lot (Production 08 §9.3): the print is recorded first (decision 77,
// D2), then the browser prints one 60 x 40 mm page per label (UI-09).
import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, ref, type Ref } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import { toApiError } from '@/shared/api/errors'
import { useLabelPrint } from '@/shared/composables/useLabelPrint'

import { lotKeys } from '../constants'
import { lotLabels } from '../labels'
import { productionService } from '../service'
import type { LotLabels } from '../types'

/** The labels of a lot, read when needed (the leftover label after a return). */
export function useLotLabelsQuery(lotId: Ref<string>, enabled: Ref<boolean>) {
  return useQuery({
    queryKey: computed(() => lotKeys.labels(lotId.value)),
    queryFn: () => productionService.getLotLabels(lotId.value),
    enabled,
  })
}

export function useLotLabels(options: { origin?: string } = {}) {
  const queryClient = useQueryClient()
  const auth = useAuthStore()
  const printer = useLabelPrint()
  const error = ref<string | null>(null)

  const mutation = useMutation({
    mutationFn: ({ lotId, portionIds }: { lotId: string; portionIds: string[] }) =>
      productionService.registerLabelPrints(lotId, portionIds),
    gcTime: 0,
  })

  /** Prints the given portions; without them, every printable label of the lot. */
  async function print(source: LotLabels, portionIds?: string[]): Promise<boolean> {
    error.value = null
    const chosen = portionIds ?? source.labels.filter((label) => label.printable).map((label) => label.portion_id)
    if (chosen.length === 0) return false
    let recorded: LotLabels
    try {
      recorded = await mutation.mutateAsync({ lotId: source.lot_id, portionIds: chosen })
    } catch (failure) {
      // LOT_EXPIRED, LOT_DEPLETED, PORTION_NOT_PRINTABLE: nothing is printed (§10)
      error.value = toApiError(failure).message
      return false
    } finally {
      mutation.reset()
    }
    queryClient.setQueryData(lotKeys.labels(source.lot_id), recorded)
    void queryClient.invalidateQueries({ queryKey: ['inventory'] })
    const labels = recorded.labels.filter((label) => chosen.includes(label.portion_id))
    const company = auth.company?.trade_name ?? ''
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
