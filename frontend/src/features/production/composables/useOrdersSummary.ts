import { useQuery } from '@tanstack/vue-query'

import { productionKeys } from '../constants'
import { dayPeriod } from '../utils'
import { useProductionApi } from './useProductionApi'

/** Cards of today in the browser's time zone (decision 31), taken when the page mounts. They do
 *  not follow the list filters. */
export function useOrdersSummary(now: Date = new Date()) {
  const { api, key } = useProductionApi()
  const day = dayPeriod(now)
  return useQuery({ queryKey: key(productionKeys.summary(day)), queryFn: () => api.getSummary(day) })
}
