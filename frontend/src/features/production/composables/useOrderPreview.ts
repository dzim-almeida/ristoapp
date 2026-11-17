import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { refDebounced } from '@vueuse/core'
import { computed, type Ref } from 'vue'

import { PREVIEW_DEBOUNCE_MS, productionKeys } from '../constants'
import type { OrderLinePayload } from '../types'
import { useProductionApi } from './useProductionApi'

/**
 * The live preview of the selection (decision 10): 400 ms after the last change (D4), only with
 * every card valid. The table keeps the last preview while the next one loads.
 */
export function useOrderPreview(payload: Ref<OrderLinePayload[] | null>) {
  const { api, key } = useProductionApi()
  // Compared as text: a new array with the same lines is not a change
  const text = computed(() => (payload.value ? JSON.stringify(payload.value) : null))
  const debounced = refDebounced(text, PREVIEW_DEBOUNCE_MS)
  const lines = computed<OrderLinePayload[]>(() => (debounced.value ? (JSON.parse(debounced.value) as OrderLinePayload[]) : []))
  const enabled = computed(() => lines.value.length > 0)
  const query = useQuery({
    queryKey: computed(() => key(productionKeys.preview(lines.value))),
    queryFn: () => api.previewOrders(lines.value),
    enabled,
    placeholderData: keepPreviousData,
  })
  return {
    preview: computed(() => (enabled.value && text.value ? (query.data.value ?? null) : null)),
    /** The first preview of a selection, or a change still in its pause. */
    loading: computed(() => text.value !== null && (text.value !== debounced.value || query.isFetching.value)),
    error: computed(() => (enabled.value ? query.error.value : null)),
    /** The preview shows what the opening sends: a stale one would let a wrong click through. */
    current: computed(() => text.value !== null && text.value === debounced.value && !query.isFetching.value && query.isSuccess.value),
    refetch: () => query.refetch(),
  }
}
