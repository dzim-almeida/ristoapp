import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { refDebounced } from '@vueuse/core'
import { computed, type Ref } from 'vue'

import { PREVIEW_DEBOUNCE_MS, stockCountKeys } from '../constants'
import { stockCountService, type RoutinePreviewBody } from '../service'

/**
 * The next dates and the unique items of the form (D2): POST /routines/preview 400 ms after the
 * last change of the schedule or of the groups; null while the schedule is incomplete.
 */
export function useRoutinePreview(body: Ref<RoutinePreviewBody | null>) {
  // Compared as text: a new object with the same fields is not a change
  const key = computed(() => JSON.stringify(body.value))
  const debouncedKey = refDebounced(key, PREVIEW_DEBOUNCE_MS)
  const debounced = computed<RoutinePreviewBody | null>(() => JSON.parse(debouncedKey.value) as RoutinePreviewBody | null)

  return useQuery({
    queryKey: computed(() => stockCountKeys.routinePreview(debounced.value)),
    queryFn: () => stockCountService.previewRoutine(debounced.value!),
    enabled: computed(() => debounced.value !== null),
    placeholderData: keepPreviousData,
    retry: false,
  })
}
