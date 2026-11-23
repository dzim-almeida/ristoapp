import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { salesKeys } from '../constants'
import { salesService } from '../service'

/** The posting as it was written (Sales 08): `['sales', 'posting', id]`. */
export function usePosting(id: Ref<string>) {
  return useQuery({
    queryKey: computed(() => salesKeys.posting(id.value)),
    queryFn: () => salesService.getPosting(id.value),
    retry: false,
  })
}
