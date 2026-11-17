// The lot detail (Production 08 §9.3): the lot, its labels, its inputs and its history. A 404
// (gone or of another company, also through the QR link) is "not found", not an error to retry.
import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, ref, type Ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { lotKeys } from '../constants'
import { useProductionApi } from './useProductionApi'

const notRetried = (count: number, error: unknown) => toApiError(error).status !== 404 && count < 1

export function useLot(lotId: Ref<string>) {
  const { api, key } = useProductionApi()
  const lot = useQuery({
    queryKey: computed(() => key(lotKeys.lot(lotId.value))),
    queryFn: () => api.getLot(lotId.value),
    retry: notRetried,
  })
  const found = computed(() => Boolean(lot.data.value))
  const labels = useQuery({
    queryKey: computed(() => key(lotKeys.labels(lotId.value))),
    queryFn: () => api.getLotLabels(lotId.value),
    enabled: found,
  })
  const inputs = useQuery({
    queryKey: computed(() => key(lotKeys.inputs(lotId.value))),
    queryFn: () => api.listLotInputs(lotId.value),
    enabled: found,
  })
  const movementsPage = ref(1)
  const movements = useQuery({
    queryKey: computed(() => key(lotKeys.movements(lotId.value, movementsPage.value))),
    queryFn: () => api.listLotMovements(lotId.value, movementsPage.value),
    enabled: found,
    placeholderData: keepPreviousData,
  })

  const notFound = computed(() => lot.isError.value && toApiError(lot.error.value).status === 404)
  return {
    lot: computed(() => lot.data.value ?? null),
    loading: computed(() => lot.isPending.value && !lot.isError.value),
    notFound,
    error: computed(() => lot.isError.value && !notFound.value),
    refetch: () => lot.refetch(),
    labels: computed(() => labels.data.value ?? null),
    inputs: computed(() => inputs.data.value ?? null),
    inputsLoading: computed(() => inputs.isPending.value),
    movements: computed(() => movements.data.value ?? null),
    movementsLoading: computed(() => movements.isPending.value),
    movementsPage,
  }
}
