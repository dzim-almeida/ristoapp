// Texts of the routines and the errors of their occurrences (Stock-Count 07 to 09 and 26).
import type { RoutineListEntry, RoutineSituation } from '@/features/stock-count/types'
import { toApiError } from '@/shared/api/errors'
import { NO_CMV_GROUPS_MESSAGE, WEEKDAY_SHORT } from '@/features/stock-count/constants'
import { calendar, formatDay, formatTime } from './days'

/** The column "Ocorrência": the day, and the red overdue line under it (decision 10). */
export function occurrenceText(routine: RoutineListEntry, now: Date): { text: string; overdue: string | null } {
  if (routine.status === 'paused') return { text: '—', overdue: null }
  if (routine.overdue_date) {
    const missed = routine.not_performed_count
    const more = missed > 0 ? ` · +${missed} ${missed === 1 ? 'não realizada' : 'não realizadas'}` : ''
    return { text: formatDay(routine.overdue_date, now), overdue: `Atrasada${more}` }
  }
  const day = routine.startable_date ?? routine.next_date
  if (!day) return { text: '—', overdue: null }
  const text = formatDay(day, now)
  return { text: text === 'Hoje' ? `Hoje · ${formatTime(routine.scheduled_time)}` : text, overdue: null }
}

/** The second line of the column "Frequência": the days and the time ("Seg · 08:30"). */
export function scheduleText(routine: RoutineListEntry): string {
  const time = formatTime(routine.scheduled_time)
  switch (routine.frequency) {
    case 'daily':
      return time
    case 'weekly':
      return `${(routine.weekdays ?? []).map((weekday) => WEEKDAY_SHORT[weekday % 7]).join(', ')} · ${time}`
    case 'biweekly': {
      // The list has no anchor date: the weekday of the next occurrence stands for it
      const day = routine.overdue_date ?? routine.next_date
      return day ? `${WEEKDAY_SHORT[calendar(day).getUTCDay()]} · ${time}` : time
    }
    case 'monthly':
      // Day 31 falls on the last day of every month (decision 19)
      return routine.month_day === null || routine.month_day >= 31 ? 'Último dia' : `Dia ${routine.month_day}`
  }
}

/** The badge: paused, the open execution's status, or scheduled (an overdue routine stays scheduled). */
export function routineSituation(routine: RoutineListEntry): RoutineSituation {
  if (routine.status === 'paused') return 'paused'
  const open = routine.open_execution?.status
  if (open === 'in_progress' || open === 'awaiting_validation') return open
  return 'scheduled'
}
/** SELECTION_EMPTY of a count of every item: nothing active, nor inactive with balance (Stock-Count 26). */
export const ALL_ITEMS_EMPTY_MESSAGE = 'Os grupos que contam no CMV não têm insumos ativos, nem inativos com saldo.'

/** The state errors of "Iniciar" and "Cancelar o dia" (§6): the alert at the top; the screen reloads. */
export function occurrenceError(error: unknown): string {
  const apiError = toApiError(error)
  switch (apiError.code) {
    case 'ROUTINE_PAUSED':
      return 'A rotina está pausada. Retome-a para iniciar.'
    // The server names the open execution ("Conclua ou cancele a contagem CT-0031...")
    case 'OCCURRENCE_BLOCKED_BY_OPEN':
    case 'CLOSING_ALREADY_OPEN':
      return apiError.message
    case 'OCCURRENCE_INVALID_DATE':
      return 'Esta data não pode ser iniciada.'
    case 'OCCURRENCE_ALREADY_STARTED':
      return 'Este dia já foi iniciado e não pode ser cancelado.'
    case 'OCCURRENCE_CANCELLED':
      return 'Este dia foi cancelado.'
    case 'ROUTINE_NO_ACTIVE_GROUPS':
      return 'A rotina não tem grupo ativo. Revise a rotina.'
    // The routine of all items (Stock-Count 26 §7)
    case 'COUNT_TOO_MANY_ITEMS':
      return 'A empresa tem mais de 1.000 insumos para contar. Use grupos, em mais de uma rotina.'
    case 'SELECTION_EMPTY':
      return ALL_ITEMS_EMPTY_MESSAGE
    // No item group counts in the CMV (Stock-Count 37 §8.6)
    case 'COUNT_NO_CMV_GROUPS':
      return NO_CMV_GROUPS_MESSAGE
    case 'ROUTINE_NOT_FOUND':
      return 'Rotina não encontrada.'
    default:
      return 'Não foi possível concluir a ação. Verifique sua conexão e tente novamente.'
  }
}
