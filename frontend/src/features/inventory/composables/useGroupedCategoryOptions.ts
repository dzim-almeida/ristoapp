import { useQueries } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { CATEGORY_OPTIONS_STALE_MS, inventoryKeys } from '../constants'
import { inventoryService } from '../service'
import { useCategoryOptions } from './useCategoryOptions'

/** The active categories of one group of the filter, or of no group (the flat list). */
export interface CategorySection {
  /** null = the flat list, when no group is chosen. */
  groupId: string | null
  groupName: string | null
  categories: { id: string; name: string }[]
}

/**
 * The categories the filter of the list offers (Inventory 49 §7.2): without a group, the flat
 * list of active categories; with groups, the active ones linked to each, under the group name.
 * It reads the group detail (≤ 15 categories each), the same query as the group screen. The
 * same category linked to two chosen groups is under both, with the same id (D11).
 */
export function useGroupedCategoryOptions(groupIds: Ref<string[]>) {
  const flat = useCategoryOptions()

  const details = useQueries({
    queries: computed(() =>
      groupIds.value.map((groupId) => ({
        queryKey: inventoryKeys.group(groupId),
        queryFn: () => inventoryService.getGroup(groupId),
        staleTime: CATEGORY_OPTIONS_STALE_MS,
      })),
    ),
  })

  /** null while something it depends on is still loading: no cleanup of the URL before it. */
  const sections = computed<CategorySection[] | null>(() => {
    if (groupIds.value.length === 0) {
      if (!flat.data.value) return null
      return [{ groupId: null, groupName: null, categories: flat.data.value }]
    }
    // A group that failed (it no longer exists) is no section; the group filter drops its id
    if (details.value.some((query) => query.isPending)) return null
    return details.value.flatMap((query) =>
      query.data
        ? [
            {
              groupId: query.data.id,
              groupName: query.data.name,
              categories: query.data.categories.filter((category) => category.is_active).map(({ id, name }) => ({ id, name })),
            },
          ]
        : [],
    )
  })

  return { sections }
}
