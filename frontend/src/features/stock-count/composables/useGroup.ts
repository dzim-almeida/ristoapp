import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'

/** One group with its ordered items; off while there is no id (the create screen). */
export function useGroup(id: Ref<string | null>) {
  return useQuery({
    queryKey: computed(() => stockCountKeys.group(id.value ?? '')),
    queryFn: () => stockCountService.getGroup(id.value!),
    enabled: computed(() => id.value !== null),
    retry: false,
  })
}
