// The labels of one item in the measurement (Stock-Count 19 §9.3): the list, "×" and the weight of
// the pot. Changing the weight reads the label again with it (D4).
import { useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, ref, type Ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'
import type { CountLabel, Unit } from '../types'

const REMOVE_FAILED = 'Não foi possível remover a etiqueta. Tente novamente.'
const WEIGHT_FAILED = 'Não foi possível salvar o peso. Tente novamente.'

export function useItemLabels(executionId: Ref<string>, itemId: Ref<string>, enabled: Ref<boolean>) {
  const queryClient = useQueryClient()
  const labels = useQuery({
    queryKey: computed(() => stockCountKeys.itemLabels(executionId.value, itemId.value)),
    queryFn: () => stockCountService.listItemLabels(executionId.value, itemId.value),
    enabled,
  })
  const error = ref<string | null>(null)
  const busy = ref(false)

  // The item, its labels and the progress read again
  const refresh = () => queryClient.invalidateQueries({ queryKey: stockCountKeys.execution(executionId.value) })

  async function remove(label: CountLabel): Promise<void> {
    busy.value = true
    error.value = null
    try {
      await stockCountService.removeItemLabel(executionId.value, itemId.value, label.portion_id)
    } catch (failure) {
      const apiError = toApiError(failure)
      error.value = apiError.code === 'LABEL_NOT_READ' ? 'Esta etiqueta não foi lida nesta contagem.' : REMOVE_FAILED
    } finally {
      busy.value = false
      await refresh()
    }
  }

  async function reweigh(label: CountLabel, weight: string, unit: Unit): Promise<void> {
    busy.value = true
    error.value = null
    try {
      await stockCountService.readCountLabel(executionId.value, { code: label.label_code, weight, weight_unit: unit })
      await refresh()
    } catch (failure) {
      const apiError = toApiError(failure)
      error.value = apiError.status === 0 ? WEIGHT_FAILED : apiError.message
    } finally {
      busy.value = false
    }
  }

  return { labels, error, busy, remove, reweigh }
}
