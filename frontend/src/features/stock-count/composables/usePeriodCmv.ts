import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'

/** The longest window the API takes: 366 days, counting both ends (Stock-Count 23 §5). */
const WINDOW_DAYS = 365

/** The day `days` before `day` (YYYY-MM-DD), in the calendar of the operational day. */
function daysBefore(day: string, days: number): string {
  const date = new Date(`${day}T12:00:00Z`)
  date.setUTCDate(date.getUTCDate() - days)
  return date.toISOString().slice(0, 10)
}

/**
 * The closed cycles as they stand today (pending item 11): no period to choose, the screen lists every cycle
 * closed in the last year. `today` is the operational day.
 */
export function usePeriodCmv(today: Ref<string>) {
  const start = computed(() => daysBefore(today.value, WINDOW_DAYS))
  const cmv = useQuery({
    queryKey: computed(() => stockCountKeys.cmvCycles(start.value, today.value)),
    queryFn: () => stockCountService.getCmvCycles(start.value, today.value),
    retry: false,
  })
  return { cmv }
}
