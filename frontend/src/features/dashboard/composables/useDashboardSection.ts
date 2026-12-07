import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, ref, type Ref } from 'vue'
import type { ZodType } from 'zod'

import { dashboardKeys, STALE_TIME_MS, type SectionName } from '../constants'
import { dashboardService } from '../service'
import { cleanQuery, retryOnce } from '../utils'

export interface SectionOptions {
  /**
   * Keeps the previous answer while a new filter loads. Only for answers where the filter does not
   * change every card: each card that depends on the filter compares the cycle of the answer (Dashboard 08 §6).
   */
  keepPrevious?: boolean
}

/**
 * Query of one section. Each section has its own key, its own schema and its own failure (decision 37).
 * The filters belong to the card: a cycle chosen there has its own key and never reuses another cycle's data.
 */
export function useDashboardSection<T>(
  name: SectionName,
  schema: ZodType<T>,
  query: Ref<Record<string, string | undefined>> = ref({}),
  options: SectionOptions = {},
) {
  return useQuery({
    queryKey: computed(() => dashboardKeys.section(name, cleanQuery(query.value))),
    queryFn: () => dashboardService.getSection(name, query.value, schema),
    staleTime: STALE_TIME_MS,
    retry: retryOnce,
    placeholderData: options.keepPrevious ? keepPreviousData : undefined,
  })
}
