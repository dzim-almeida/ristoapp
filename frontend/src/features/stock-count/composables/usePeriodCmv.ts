import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { stockCountKeys } from '../constants'
import { cmvQuery, parseCmvQuery, type CmvFilters } from '../schemas/cmv-filters.schema'
import { stockCountService } from '../service'

/** The CMV by closed cycle of a period (Stock-Count 24 and 32): the period lives in the URL (D4); `today` is the operational day. */
export function usePeriodCmv(today: Ref<string>) {
  const route = useRoute()
  const router = useRouter()
  const filters = computed<CmvFilters>(() => parseCmvQuery(route.query, today.value))
  // F17: the current week or month still runs; the API takes it only up to today (Stock-Count 23 §5)
  const end = computed(() => (filters.value.end > today.value ? today.value : filters.value.end))
  const cmv = useQuery({
    queryKey: computed(() => stockCountKeys.cmvCycles(filters.value.start, end.value)),
    queryFn: () => stockCountService.getCmvCycles(filters.value.start, end.value),
    retry: false,
  })
  function setFilters(next: CmvFilters): void {
    void router.replace({ query: cmvQuery(next) })
  }
  return { filters, cmv, setFilters }
}
