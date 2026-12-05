import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { refDebounced } from '@vueuse/core'
import { computed, type Ref } from 'vue'

import type { ComboboxOption } from '@/shared/components'

import { ITEM_SEARCH_MIN, SEARCH_DEBOUNCE_MS, movementsKeys } from '../constants'
import { declaredLossesService } from '../service'
import type { LossItemOption } from '../types'

export interface LossItemSource {
  search: (term: string) => Promise<LossItemOption[]>
  /** The device keeps its answers apart from the app's (Operational 10). */
  device?: boolean
}

const APP_SOURCE: LossItemSource = { search: (term) => declaredLossesService.searchItems(term) }

/** Raw items for the loss dialog, after a pause, from 2 letters on; the options keep the unit. */
export function useLossItemSearch(term: Ref<string>, source: LossItemSource = APP_SOURCE) {
  const debounced = refDebounced(computed(() => term.value.trim()), SEARCH_DEBOUNCE_MS)
  const enabled = computed(() => debounced.value.length >= ITEM_SEARCH_MIN)
  const query = useQuery({
    queryKey: computed(() => (source.device ? ['device', ...movementsKeys.lossItemSearch(debounced.value)] : movementsKeys.lossItemSearch(debounced.value))),
    queryFn: () => source.search(debounced.value),
    enabled,
    placeholderData: keepPreviousData,
  })
  const items = computed<LossItemOption[]>(() => (enabled.value ? (query.data.value ?? []) : []))
  return {
    items,
    options: computed<ComboboxOption[]>(() =>
      items.value.map((item) => ({ value: item.id, label: item.name, description: item.category.name })),
    ),
    loading: computed(
      () => term.value.trim().length >= ITEM_SEARCH_MIN && (term.value.trim() !== debounced.value || query.isFetching.value),
    ),
  }
}
