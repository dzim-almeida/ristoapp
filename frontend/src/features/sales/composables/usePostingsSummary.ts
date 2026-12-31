import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { salesKeys } from '../constants'
import { salesService } from '../service'
import type { SalesRange } from '../types'

/** The four cards, all over the sales days of the filter (Sales 39; decision 262). */
export function usePostingsSummary(range: Ref<SalesRange>) {
  return useQuery({
    queryKey: computed(() => salesKeys.summary(range.value)),
    queryFn: () => salesService.getPostingsSummary(range.value),
    placeholderData: keepPreviousData,
  })
}
