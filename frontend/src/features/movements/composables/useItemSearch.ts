import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { refDebounced } from '@vueuse/core'
import { computed, ref, type Ref } from 'vue'

import type { ComboboxOption } from '@/shared/components'
import { formatDecimal } from '@/shared/utils/decimal'

import { ITEM_SEARCH_MIN, SEARCH_DEBOUNCE_MS, UNIT_LABELS, movementsKeys } from '../constants'
import { movementsService } from '../service'
import type { ItemOption } from '../types'

/** "Filé mignon · PROD-0012" with "Carnes · Saldo 45,5 kg" under it (§7.1). */
export function toComboboxOption(item: ItemOption): ComboboxOption {
  return {
    value: item.id,
    label: item.sku ? `${item.name} · ${item.sku}` : item.name,
    description: `${item.category?.name ?? 'Sem categoria'} · Saldo ${formatDecimal(item.stock)} ${UNIT_LABELS[item.unit]}`,
  }
}

/**
 * Suggestions of active items after a 300 ms pause, from 2 letters on (§7.1). The raw items only,
 * unless the kind allows any (Transactions 21: a semi-prepared item leaves its "Sem lote").
 */
export function useItemSearch(term: Ref<string>, kind: Ref<'raw' | 'any'> = ref('raw')) {
  const debounced = refDebounced(computed(() => term.value.trim()), SEARCH_DEBOUNCE_MS)
  const enabled = computed(() => debounced.value.length >= ITEM_SEARCH_MIN)
  const query = useQuery({
    queryKey: computed(() => movementsKeys.itemSearch(debounced.value, kind.value)),
    queryFn: () => movementsService.searchItems(debounced.value, kind.value),
    enabled,
    placeholderData: keepPreviousData,
  })
  return {
    options: computed(() => (enabled.value ? (query.data.value ?? []).map(toComboboxOption) : [])),
    // Also while the pause runs: the list says "Buscando..." instead of the old results
    loading: computed(
      () => term.value.trim().length >= ITEM_SEARCH_MIN && (term.value.trim() !== debounced.value || query.isFetching.value),
    ),
  }
}
