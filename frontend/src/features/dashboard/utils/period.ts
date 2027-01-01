// The name and the dates of the period on the screen (Dashboard 07 §6.1)
import type { SelectedPeriod } from '../types'
import { dayRange, monthName, plural, shortDate } from './format'

const cyclesOf = (cycles: number): string => (cycles === 0 ? 'sem ciclo' : plural(cycles, 'ciclo', 'ciclos'))

/** "Novembro · 2 ciclos". */
export function periodTitle({ period, stage, cycles, first_month: month, year }: SelectedPeriod): string {
  if (stage === 'no_count') return 'Desde o início do uso'
  if (stage === 'open' || stage === 'first_count') return 'Ciclo em aberto'
  switch (period) {
    case 'month':
      return `${monthName(month!)} · ${cyclesOf(cycles)}`
    case 'last_3_months':
      return `Últimos 3 meses · ${cyclesOf(cycles)}`
    case 'year':
      return `Ano ${year} · ${cyclesOf(cycles)}`
    case 'custom':
      return `Personalizado · ${cyclesOf(cycles)}`
    case 'last_3_cycles':
      return cycles > 1 ? `Últimos ${cycles} ciclos` : 'Último ciclo'
    default:
      return 'Último ciclo'
  }
}

/** "26/10 a 03/12"; "desde 03/12" while the cycle is open. */
export function periodDates({ stage, start_day: start, end_day: end }: SelectedPeriod): string {
  if (stage === 'no_count') return 'até hoje'
  if (start === null || end === null) return ''
  return stage === 'closed' ? dayRange(start, end) : `desde ${shortDate(start)}`
}

/** What an empty period is called in a sentence: "em outubro", "em 2025", "entre as duas contagens". */
export function periodInSentence({ period, first_month: month, year }: SelectedPeriod): string {
  if (period === 'month') return `em ${monthName(month!).toLowerCase()}`
  if (period === 'year') return `em ${year}`
  return period === 'custom' ? 'entre as duas contagens' : 'nos últimos 3 meses'
}
