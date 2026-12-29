import { refDebounced } from '@vueuse/core'
import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, ref, type Ref } from 'vue'

import { ITEM_SEARCH_MIN, SEARCH_DEBOUNCE_MS, stockCountKeys } from '../constants'
import { stockCountService } from '../service'
import type { ItemSearch, ItemTypeFilter } from '../types'

/**
 * The item search of the add items dialog (Stock-Count 08 §8): after a 300 ms pause, from 2 letters
 * or as soon as a filter is chosen; one page of up to 100 active items.
 */
export function useItemPicker(enabled: Ref<boolean>) {
  const search = ref('')
  const categoryId = ref<string | null>(null)
  const type = ref<ItemTypeFilter | null>(null)
  const debounced = refDebounced(search, SEARCH_DEBOUNCE_MS)

  const query = computed<ItemSearch>(() => ({ search: debounced.value.trim(), categoryId: categoryId.value, type: type.value }))
  const ready = computed(
    () => enabled.value && (query.value.search.length >= ITEM_SEARCH_MIN || categoryId.value !== null || type.value !== null),
  )

  const result = useQuery({
    queryKey: computed(() => stockCountKeys.itemSearch(query.value)),
    queryFn: () => stockCountService.searchItems(query.value),
    enabled: ready,
    placeholderData: keepPreviousData,
  })

  return {
    search,
    categoryId,
    type,
    ready,
    result,
    clearFilters: () => {
      categoryId.value = null
      type.value = null
    },
    reset: () => {
      search.value = ''
      categoryId.value = null
      type.value = null
    },
  }
}
