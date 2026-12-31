import { computed, ref, watch, type Ref } from 'vue'

import type { ConsumptionRow, ItemKindFilter } from '../types'
import { filterExpectedItems, sortByValue, sumValues } from '../utils'

/**
 * The order, the search, the kind filter and the page of the expected consumption (Sales 36 §8.4):
 * the review and the result list every item already, so it all happens in the client (D5). The total
 * is of the whole list, not of the filtered one.
 */
export function useExpectedItems(rows: Ref<ConsumptionRow[]>, pageSize: number) {
  const search = ref('')
  const kind = ref<ItemKindFilter | null>(null)
  const page = ref(1)

  const sorted = computed(() => sortByValue(rows.value))
  const visible = computed(() => filterExpectedItems(sorted.value, { search: search.value, kind: kind.value }, (row) => row.isResale))
  const total = computed(() => sumValues(rows.value))
  // Another filter: back to the first page
  watch([search, kind, rows], () => (page.value = 1))
  const pageRows = computed(() => visible.value.slice((page.value - 1) * pageSize, page.value * pageSize))
  const filtered = computed(() => search.value.trim() !== '' || kind.value !== null)

  return { search, kind, page, visible, pageRows, total, filtered }
}
