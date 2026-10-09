import { useQuery } from '@tanstack/vue-query'
import { refDebounced } from '@vueuse/core'
import { computed, type Ref } from 'vue'

import { inventoryKeys, SIMILAR_DEBOUNCE_MS, SIMILAR_MIN_LENGTH, SIMILAR_STALE_MS } from '../constants'
import { inventoryService } from '../service'
import type { SimilarItem } from '../types'
import { normalizeName } from '../utils'

interface SimilarOptions {
  /** The item being edited does not count as similar to itself (Inventory 08). */
  excludeItemId?: Ref<string | null>
  /** Asks only while true (the edition asks only after the name changes). */
  enabled?: Ref<boolean>
}

/**
 * Items with a similar name while the name is typed (decision 14). A warning only: a failed
 * request shows nothing, and the API 409 still protects the identical name (Inventory 07 D4).
 */
export function useSimilarItems(name: Ref<string>, options: SimilarOptions = {}) {
  const debounced = refDebounced(name, SIMILAR_DEBOUNCE_MS)
  const normalized = computed(() => normalizeName(debounced.value))
  const excludeItemId = computed(() => options.excludeItemId?.value ?? null)

  const query = useQuery({
    queryKey: computed(() => inventoryKeys.similar(normalized.value, excludeItemId.value)),
    queryFn: ({ signal }) =>
      inventoryService.findSimilarItems(debounced.value.trim(), { excludeItemId: excludeItemId.value, signal }),
    enabled: computed(() => normalized.value.length >= SIMILAR_MIN_LENGTH && (options.enabled?.value ?? true)),
    staleTime: SIMILAR_STALE_MS,
    retry: false,
  })

  // Errors and short names show nothing; a stale answer for an older text is ignored too
  const results = computed<SimilarItem[]>(() => {
    if (query.isError.value || normalized.value.length < SIMILAR_MIN_LENGTH) return []
    if (normalizeName(name.value) !== normalized.value) return []
    return query.data.value ?? []
  })

  return {
    /** The item with the same normalized name, when there is one. */
    exact: computed(() => results.value.find((item) => item.is_exact) ?? null),
    similar: computed(() => results.value.filter((item) => !item.is_exact)),
  }
}
