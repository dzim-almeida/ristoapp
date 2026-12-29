// The lot detail (Production 08 §9.3): the lot, its labels, the order that made it and its history. A 404
// (gone or of another company, also through the QR link) is "not found", not an error to retry.
import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, ref, type Ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { lotKeys, productionKeys } from '../constants'
import { useProductionApi } from './useProductionApi'

const notRetried = (count: number, error: unknown) => toApiError(error).status !== 404 && count < 1

/** `withMovements`: the history is the writers' (Inventory 33 D1); the cook and the device never ask it. */
export function useLot(lotId: Ref<string>, withMovements: Ref<boolean> = ref(true)) {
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
  // "Insumos da receita" (Production 21, D05): the items of the order of the lot, with the lots read
  const orderId = computed(() => lot.data.value?.reference_id ?? '')
  const order = useQuery({
    queryKey: computed(() => key(productionKeys.order(orderId.value))),
    queryFn: () => api.getOrder(orderId.value),
    enabled: computed(() => orderId.value !== ''),
  })
  const movementsPage = ref(1)
  const movements = useQuery({
    queryKey: computed(() => key(lotKeys.movements(lotId.value, movementsPage.value))),
    queryFn: () => api.listLotMovements(lotId.value, movementsPage.value),
    enabled: computed(() => found.value && withMovements.value),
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
    inputs: computed(() => order.data.value?.items ?? null),
    inputsLoading: computed(() => order.isPending.value),
    movements: computed(() => movements.data.value ?? null),
    movementsLoading: computed(() => movements.isPending.value),
    movementsPage,
  }
}
