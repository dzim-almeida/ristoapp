import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { CLOSED_DAYS_SHOWN_DAYS, salesKeys } from '../constants'
import { salesService } from '../service'
import { addDays, dayMonth, suggestPeriod } from '../utils'
import { useSalesStatus } from './useSalesStatus'

/**
 * The period of a new posting (Sales 37 §7.3): from the first open day to yesterday, without the days
 * marked without sales. A failure to read the marks suggests without them.
 */
export function usePeriodSuggestion(today: Ref<string>) {
  const status = useSalesStatus()
  const postedUntil = computed(() => status.data.value?.posted_until ?? null)
  const range = computed(() => {
    if (!postedUntil.value) return null
    const first = addDays(postedUntil.value, 1)
    const oldest = addDays(today.value, -CLOSED_DAYS_SHOWN_DAYS)
    const start = first < oldest ? oldest : first
    const end = addDays(today.value, -1)
    return start <= end ? { start, end } : null
  })
  const closed = useQuery({
    queryKey: computed(() => [...salesKeys.closedDays, range.value?.start ?? null, range.value?.end ?? null]),
    queryFn: () => salesService.listClosedDays(range.value!.start, range.value!.end),
    enabled: computed(() => range.value !== null),
    retry: false,
  })

  const settled = computed(
    () => status.data.value !== undefined && (range.value === null || closed.data.value !== undefined || closed.isError.value),
  )
  const suggestion = computed(() =>
    settled.value
      ? suggestPeriod(postedUntil.value, new Set((closed.data.value ?? []).map((mark) => mark.day)), today.value)
      : null,
  )
  const hint = computed(() => {
    if (!settled.value || !postedUntil.value) return null
    return suggestion.value
      ? 'Sugerido: do dia seguinte ao último lançamento até ontem.'
      : `As vendas já estão lançadas até ${dayMonth(postedUntil.value)}. Informe o período deste relatório.`
  })

  /** The marks are being read again: the suggestion may be of before. */
  const fetching = computed(() => status.isFetching.value || closed.isFetching.value)

  return { suggestion, hint, fetching }
}
