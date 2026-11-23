import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { salesKeys } from '../constants'
import { salesService } from '../service'
import type { PostingsQuery } from '../types'

/** Page of the history. keepPreviousData: paging keeps the current rows until the new ones arrive. */
export function usePostings(query: Ref<PostingsQuery>) {
  return useQuery({
    queryKey: computed(() => salesKeys.list(query.value)),
    queryFn: () => salesService.listPostings(query.value),
    placeholderData: keepPreviousData,
  })
}
