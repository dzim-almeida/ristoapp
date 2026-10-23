import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { refDebounced } from '@vueuse/core'
import { computed, type Ref } from 'vue'

import { ITEM_SEARCH_MIN, recipeKeys, SEARCH_DEBOUNCE_MS } from '../constants'
import { recipesService } from '../service'

/** Active items for the composition after a 300 ms pause, from 2 letters on (Tech-spec 07 §8.3). */
export function useItemSearch(term: Ref<string>) {
  const debounced = refDebounced(computed(() => term.value.trim()), SEARCH_DEBOUNCE_MS)
  const enabled = computed(() => debounced.value.length >= ITEM_SEARCH_MIN)
  const query = useQuery({
    queryKey: computed(() => recipeKeys.itemSearch(debounced.value)),
    queryFn: ({ signal }) => recipesService.searchItems(debounced.value, signal),
    enabled,
    placeholderData: keepPreviousData,
  })
  return {
    items: computed(() => (enabled.value ? (query.data.value ?? []) : [])),
    // Also while the pause runs: the list says "Buscando..." instead of the old results
    loading: computed(
      () => term.value.trim().length >= ITEM_SEARCH_MIN && (term.value.trim() !== debounced.value || query.isFetching.value),
    ),
  }
}
