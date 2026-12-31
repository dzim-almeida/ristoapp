import { useQuery, useQueryClient } from '@tanstack/vue-query'
import { ref, watch, type Ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { CLOSED_DAYS_SAVE_FAILED, CLOSED_DAYS_SHOWN_DAYS, salesKeys, STOCK_COUNT_KEY } from '../constants'
import { salesService } from '../service'
import { addDays, operationalToday } from '../utils'

/** The server message goes at the field for these (Sales 29 §9). */
const FIELD_CODES = new Set(['DAY_HAS_SALES', 'CLOSED_DAYS_INVALID'])

/**
 * The days without sales of the last year, read only while the dialog is open, and their marking
 * (Sales 29 §7). A marked day changes the CMV %: the counts are read again with the sales.
 */
export function useClosedDays(open: Ref<boolean>) {
  const queryClient = useQueryClient()
  // Read each time the dialog opens: a page left open overnight gets the new day
  const today = ref(operationalToday(new Date()))
  watch(open, (isOpen) => {
    if (isOpen) today.value = operationalToday(new Date())
  })

  const query = useQuery({
    queryKey: salesKeys.closedDays,
    queryFn: () => salesService.listClosedDays(addDays(today.value, 1 - CLOSED_DAYS_SHOWN_DAYS), today.value),
    enabled: open,
  })

  const saving = ref(false)
  const fieldError = ref<string | null>(null)
  const saveError = ref<string | null>(null)

  function reload(): void {
    void queryClient.invalidateQueries({ queryKey: salesKeys.all })
    void queryClient.invalidateQueries({ queryKey: STOCK_COUNT_KEY })
  }

  function reset(): void {
    fieldError.value = null
    saveError.value = null
  }

  async function write(action: () => Promise<unknown>, onError: (failure: unknown) => void): Promise<boolean> {
    if (saving.value) return false
    saving.value = true
    reset()
    try {
      await action()
      reload()
      return true
    } catch (failure) {
      onError(failure)
      return false
    } finally {
      saving.value = false
    }
  }

  /** One day (start = end) or a period, all or nothing. True when it was marked. */
  const mark = (start: string, end: string) =>
    write(
      () => salesService.markClosedDays(start, end),
      (failure) => {
        const error = toApiError(failure)
        if (FIELD_CODES.has(error.code)) fieldError.value = error.message
        else saveError.value = CLOSED_DAYS_SAVE_FAILED
      },
    )

  const unmark = (day: string) =>
    write(
      () => salesService.unmarkClosedDay(day),
      (failure) => {
        // Already unmarked elsewhere: the list is read again and there is nothing to say
        if (toApiError(failure).code === 'CLOSED_DAY_NOT_FOUND') reload()
        else saveError.value = CLOSED_DAYS_SAVE_FAILED
      },
    )

  return { today, query, saving, fieldError, saveError, mark, unmark, reset }
}
