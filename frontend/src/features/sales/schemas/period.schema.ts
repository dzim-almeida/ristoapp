// Rules of the period, the same as the backend (Sales 04 §6.3), with its messages. The server stays
// the authority (PERIOD_INVALID, PERIOD_TOO_LONG); this only answers before the request.
import type { PostingPeriod } from '../types'
import { addDays } from '../utils'

export const PERIOD_MAX_DAYS = 92

export const PERIOD_MESSAGES = {
  endBeforeStart: 'O fim do período deve ser depois do início.',
  endAfterTomorrow: 'O fim do período não pode passar de amanhã.',
  startAfterTomorrow: 'O início do período não pode passar de amanhã.',
  tooLong: 'O período pode ter no máximo 92 dias.',
}

/** The first broken rule, or null. `today` is the browser's day (decision 22). */
export function periodError(period: PostingPeriod, today: string): string | null {
  const tomorrow = addDays(today, 1)
  if (period.end < period.start) return PERIOD_MESSAGES.endBeforeStart
  if (period.start > tomorrow) return PERIOD_MESSAGES.startAfterTomorrow
  if (period.end > tomorrow) return PERIOD_MESSAGES.endAfterTomorrow
  if (addDays(period.start, PERIOD_MAX_DAYS - 1) < period.end) return PERIOD_MESSAGES.tooLong
  return null
}
