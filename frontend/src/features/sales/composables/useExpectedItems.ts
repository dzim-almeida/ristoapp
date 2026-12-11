import { computed, ref, watch, type Ref } from 'vue'

import type { ItemKindFilter, PreviewItem } from '../types'
import { filterExpectedItems } from '../utils'

/**
 * The search, the kind filter and the page of the expected consumption (Sales 21 §9): the review
 * and the result list every item already, so it all happens in the client (D5).
 */
export function useExpectedItems<T extends Pick<PreviewItem, 'item_id' | 'name' | 'kind'>>(
  items: Ref<T[]>,
  isResale: (item: T) => boolean,
  pageSize: number,
) {
  const search = ref('')
  const kind = ref<ItemKindFilter | null>(null)
  const page = ref(1)

  const visible = computed(() => filterExpectedItems(items.value, { search: search.value, kind: kind.value }, isResale))
  // Another filter: back to the first page
  watch([search, kind, items], () => (page.value = 1))
  const pageRows = computed(() => visible.value.slice((page.value - 1) * pageSize, page.value * pageSize))
  const filtered = computed(() => search.value.trim() !== '' || kind.value !== null)

  return { search, kind, page, visible, pageRows, filtered }
}
