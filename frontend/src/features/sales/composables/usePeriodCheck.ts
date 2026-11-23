import { useQuery } from '@tanstack/vue-query'
import { refDebounced } from '@vueuse/core'
import { computed, type Ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { PERIOD_CHECK_DEBOUNCE_MS, salesKeys } from '../constants'
import { periodError } from '../schemas/period.schema'
import { salesService } from '../service'
import type { PostingPeriod } from '../types'

/**
 * The rules of the period on the screen and the overlaps from the server (Sales 11 §9.4, D3). The
 * server answers PERIOD_INVALID or PERIOD_TOO_LONG with its own message, shown on the field.
 */
export function usePeriodCheck(period: Ref<PostingPeriod | null>, today: Ref<string>) {
  const localError = computed(() => (period.value ? periodError(period.value, today.value) : null))
  const valid = computed(() => period.value !== null && localError.value === null)
  const checked = refDebounced(
    computed(() => (valid.value ? period.value : null)),
    PERIOD_CHECK_DEBOUNCE_MS,
  )

  const query = useQuery({
    queryKey: computed(() => salesKeys.periodCheck(checked.value)),
    queryFn: () => salesService.checkPeriod(checked.value!),
    enabled: computed(() => checked.value !== null),
    retry: false,
  })

  const serverError = computed(() => {
    if (!query.error.value) return null
    const error = toApiError(query.error.value)
    return error.code === 'PERIOD_INVALID' || error.code === 'PERIOD_TOO_LONG' ? error.message : null
  })

  return {
    error: computed(() => localError.value ?? serverError.value),
    overlaps: computed(() => (valid.value ? (query.data.value ?? []) : [])),
    /** Valid on the screen and not refused by the server. */
    valid: computed(() => valid.value && serverError.value === null),
  }
}
