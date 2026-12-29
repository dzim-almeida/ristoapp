import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { refDebounced } from '@vueuse/core'
import { computed, type Ref } from 'vue'

import { PREVIEW_DEBOUNCE_MS, stockCountKeys } from '../constants'
import type { SelectionBody } from '../schemas/new-count-form.schema'
import { stockCountService } from '../service'

/** The deduplicated summary of the ad hoc selection (§8): 400 ms after the last change; off while empty. */
export function useSelectionPreview(body: Ref<SelectionBody | null>) {
  // Compared as text: a new object with the same fields is not a change
  const key = computed(() => JSON.stringify(body.value))
  const debouncedKey = refDebounced(key, PREVIEW_DEBOUNCE_MS)
  const debounced = computed<SelectionBody | null>(() => JSON.parse(debouncedKey.value) as SelectionBody | null)

  return useQuery({
    queryKey: computed(() => stockCountKeys.selectionPreview(debounced.value)),
    queryFn: () => stockCountService.previewSelection(debounced.value!),
    enabled: computed(() => debounced.value !== null),
    placeholderData: keepPreviousData,
    retry: false,
  })
}
