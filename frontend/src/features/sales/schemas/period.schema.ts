// Rules of the period, the same as the backend (Sales 04 §6.3), with its messages. The server stays
// the authority (PERIOD_INVALID, PERIOD_TOO_LONG); this only answers before the request.
import { PERIOD_MAX_DAYS } from '../constants'
import type { PostingPeriod } from '../types'
import { addDays } from '../utils'

export { PERIOD_MAX_DAYS }

export const PERIOD_MESSAGES = {
  endBeforeStart: 'O fim do período deve ser depois do início.',
  endAfterToday: 'O fim do período não pode passar de hoje.',
  startAfterToday: 'O início do período não pode passar de hoje.',
  tooLong: 'O período pode ter no máximo 92 dias.',
}

/** The first broken rule, or null. `today` is the operational day (decision 250). */
export function periodError(period: PostingPeriod, today: string): string | null {
  if (period.end < period.start) return PERIOD_MESSAGES.endBeforeStart
  if (period.start > today) return PERIOD_MESSAGES.startAfterToday
  if (period.end > today) return PERIOD_MESSAGES.endAfterToday
  if (addDays(period.start, PERIOD_MAX_DAYS - 1) < period.end) return PERIOD_MESSAGES.tooLong
  return null
}
