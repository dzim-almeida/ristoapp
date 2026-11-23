import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { refDebounced } from '@vueuse/core'
import { computed, type Ref } from 'vue'

import { OPTIONS_STALE_MS, SEARCH_DEBOUNCE_MS, salesKeys } from '../constants'
import { salesService } from '../service'

/**
 * The targets of the "Ligar a" field (Sales 04 §5): recipes, resale items and the items not marked
 * yet. A short term lists the first of each group (the backend decides), so it always runs.
 */
export function useProductOptions(term: Ref<string>, enabled: Ref<boolean>) {
  const debounced = refDebounced(computed(() => term.value.trim()), SEARCH_DEBOUNCE_MS)
  return useQuery({
    queryKey: computed(() => salesKeys.options(debounced.value)),
    queryFn: () => salesService.searchProductOptions(debounced.value),
    enabled,
    staleTime: OPTIONS_STALE_MS,
    placeholderData: keepPreviousData,
  })
}
