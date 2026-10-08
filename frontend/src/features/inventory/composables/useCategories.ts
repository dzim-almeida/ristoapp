import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { inventoryKeys } from '../constants'
import { inventoryService } from '../service'
import type { CategoryFilters } from '../types'

/** Page of the category list; keeps the current rows while the next ones load. */
export function useCategories(filters: Ref<CategoryFilters>) {
  return useQuery({
    queryKey: computed(() => inventoryKeys.categories(filters.value)),
    queryFn: () => inventoryService.listCategories(filters.value),
    placeholderData: keepPreviousData,
  })
}
