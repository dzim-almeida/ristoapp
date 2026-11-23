import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { salesKeys } from '../constants'
import { salesService } from '../service'

/** The four cards; the consumption follows the period of the filter (Sales 08 §5). */
export function usePostingsSummary(confirmedFrom: Ref<string | null>) {
  return useQuery({
    queryKey: computed(() => salesKeys.summary(confirmedFrom.value)),
    queryFn: () => salesService.getPostingsSummary(confirmedFrom.value),
    placeholderData: keepPreviousData,
  })
}
