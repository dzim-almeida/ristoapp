import { useQuery } from '@tanstack/vue-query'

import { productionKeys } from '../constants'
import { productionService } from '../service'
import { dayPeriod } from '../utils'

/** Cards of today in the browser's time zone (decision 31), taken when the page mounts. They do
 *  not follow the list filters. */
export function useOrdersSummary(now: Date = new Date()) {
  const day = dayPeriod(now)
  return useQuery({ queryKey: productionKeys.summary(day), queryFn: () => productionService.getSummary(day) })
}
