import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { toApiError } from '@/shared/api/errors'

import { PERIOD_QUERY_KEYS, readPeriodQuery, toPeriodQuery } from '../schemas/period-query.schema'
import type { PeriodChoice } from '../types'

const REFUSED = ['PERIOD_INVALID', 'PERIOD_COUNT_NOT_FOUND']

/**
 * The period of the Painel and of its pages, kept in the URL: a copied link opens the same numbers. Always
 * router.replace, so choosing periods does not fill the history.
 */
export function usePeriod() {
  const route = useRoute()
  const router = useRouter()

  const period = computed<PeriodChoice | null>(() => readPeriodQuery(route.query))

  /** The other filters stay; the page and the group do not, because the list is another one and may not have the group. */
  async function select(choice: PeriodChoice | null): Promise<void> {
    const dropped: string[] = [...PERIOD_QUERY_KEYS, 'pagina', 'grupo']
    const kept = Object.fromEntries(Object.entries(route.query).filter(([key]) => !dropped.includes(key)))
    await router.replace({ query: { ...kept, ...toPeriodQuery(choice) } })
  }

  /** A period the API does not know (an old link, a reversed count) opens the default one, without a message. */
  function dropRefused(error: unknown): void {
    if (period.value !== null && REFUSED.includes(toApiError(error).code)) void select(null)
  }

  return { period, select, dropRefused }
}
