// The sales in the count and in the CMV (Stock-Count 61): the options of the last day of sales and the texts
// of why a cycle has no CMV %.
import type { SelectOption } from '@/shared/components'

import type { CycleSales, SalesPosting } from '../schemas/cmv.schema'
import type { SalesDay } from '../schemas/execution-detail.schema'
import { dayDate, periodLabel } from './cmv'
import { addDays, weekdayDay } from './days'

/** A very old closing has months of days: only the newest are listed (§8.1). */
const MAX_DAY_OPTIONS = 60
/** Long lists of postings or pairs show these and "e mais N" (§8.4). */
const MAX_LINES = 5

/** "Ter 24/11/2026". */
export const salesDayLabel = (day: string): string => `${weekdayDay(day)}/${day.slice(0, 4)}`

/** The days between the limits, the newest first, always with the suggested and the confirmed ones. */
export function salesDayOptions({ earliest, latest, suggested, confirmed }: SalesDay): SelectOption[] {
  const days: string[] = []
  for (let day = latest; day >= earliest; day = addDays(day, -1)) days.push(day)
  const kept = days.filter((day, index) => index < MAX_DAY_OPTIONS || day === suggested || day === confirmed)
  return kept.map((day) => ({ value: day, label: day === suggested ? `${salesDayLabel(day)} (sugerido)` : salesDayLabel(day) }))
}

/** The day a field starts with: the confirmed one, when the API still accepts it, or the suggested one. */
export function initialSalesDay({ earliest, latest, suggested, confirmed }: SalesDay): string | null {
  return confirmed !== null && confirmed >= earliest && confirmed <= latest ? confirmed : suggested
}

const shortDay = (day: string): string => `${day.slice(8, 10)}/${day.slice(5, 7)}`

/** "03/11, 05/11 a 07/11". */
export const rangesText = (ranges: { start: string; end: string }[]): string =>
  ranges.map(({ start, end }) => (start === end ? shortDay(start) : `${shortDay(start)} a ${shortDay(end)}`)).join(', ')

/** The last day of sales of the closing a posting crosses: the final one when it passes the end of the
 * cycle, otherwise the one before its start. */
export function crossingDeadline(sales: Pick<CycleSales, 'start' | 'end'>, posting: SalesPosting): string | null {
  if (sales.end !== null && posting.period_end > sales.end) return sales.end
  return sales.start === null ? null : addDays(sales.start, -1)
}

/** A piece of a reason: text, or the code of a posting, which the screen links to it. */
export type SalesReasonPart = string | { code: string; postingId: string }

export type SalesReasonAction =
  | { kind: 'confirm-day' | 'check-day'; executionId: string; label: string }
  | { kind: 'new-posting' | 'closed-days'; label: string }

export interface SalesReasonLine {
  key: string
  parts: SalesReasonPart[]
  actions: SalesReasonAction[]
}

const UNKNOWN_REASON = 'Não foi possível comparar com as vendas deste ciclo.'

const link = ({ id, code }: SalesPosting): SalesReasonPart => ({ code, postingId: id })

function capped(key: string, items: SalesReasonPart[][]): SalesReasonLine[] {
  const lines = items.slice(0, MAX_LINES).map((parts, index) => ({ key: `${key}-${index}`, parts, actions: [] }))
  const left = items.length - lines.length
  return left > 0 ? [...lines, { key: `${key}-more`, parts: [`e mais ${left}`], actions: [] }] : lines
}

function reasonLines(reason: string, sales: CycleSales, finalId: string): SalesReasonLine[] {
  const line = (parts: SalesReasonPart[], actions: SalesReasonAction[] = []) => [{ key: reason, parts, actions }]
  switch (reason) {
    case 'sales_day_unconfirmed': {
      const closings = sales.unconfirmed_closings
      if (closings.length === 0) return []
      return line(
        [`Dia de vendas não confirmado em ${closings.map((closing) => closing.code).join(' e ')}.`],
        closings.map((closing) => ({
          kind: 'confirm-day' as const,
          executionId: closing.id,
          label: closings.length === 1 ? 'Confirmar o dia' : `Confirmar o dia de ${closing.code}`,
        })),
      )
    }
    case 'empty_window':
      return line(['Não há nenhum dia de venda entre os dois fechamentos.'], [{ kind: 'check-day', executionId: finalId, label: 'Conferir o dia' }])
    case 'crossing_posting':
      return capped(
        reason,
        sales.crossing_postings.map((posting) => {
          const deadline = crossingDeadline(sales, posting)
          const period = periodLabel('livre', { start: posting.period_start, end: posting.period_end })
          const hint = deadline ? ` Lance as vendas em períodos que terminem no dia ${dayDate(deadline)}.` : ''
          return ['O lançamento ', link(posting), ` (${period}) atravessa o fechamento.${hint}`]
        }),
      )
    case 'missing_days':
      if (sales.missing_days.length === 0) return []
      return line(
        [`Faltam vendas de ${rangesText(sales.missing_days)}.`],
        [
          { kind: 'new-posting', label: 'Lançar vendas' },
          { kind: 'closed-days', label: 'Marcar dia sem vendas' },
        ],
      )
    case 'unconfirmed_overlap':
      return capped(
        reason,
        sales.overlaps.map(({ first, second }) => [link(first), ' e ', link(second), ' têm dias em comum. Confirme que são vendas diferentes ou cancele um deles.']),
      )
    case 'missing_value':
      return capped(
        reason,
        sales.postings_without_value.map((posting) => [link(posting), ' não tem valor de venda. Cancele e lance de novo com o valor.']),
      )
    case 'incomplete_value':
      // The button that confirms is in the detail of the posting, with the products in sight (Stock-Count 69 D1)
      return capped(
        reason,
        sales.postings_incomplete_value.map((posting) => [link(posting), ' tem produtos sem valor de venda. Confirme o faturamento no lançamento.']),
      )
    case 'no_revenue':
      return line(['Todos os dias do ciclo estão marcados como sem vendas: não há faturamento para comparar.'])
    default:
      return []
  }
}

/** Why the cycle has no CMV %, in the order of the API, with what to do. Never empty: a reason the screen does
 * not know, or one without its detail, gets the general text. */
export function salesReasonLines(sales: CycleSales, finalId: string): SalesReasonLine[] {
  const general = (key: string): SalesReasonLine => ({ key, parts: [UNKNOWN_REASON], actions: [] })
  if (sales.reasons.length === 0) return [general('none')]
  return sales.reasons.flatMap((reason) => {
    const lines = reasonLines(reason, sales, finalId)
    return lines.length > 0 ? lines : [general(reason)]
  })
}

const SHORT_REASONS: Record<string, string> = {
  sales_day_unconfirmed: 'Dia não confirmado',
  empty_window: 'Sem dia de venda',
  crossing_posting: 'Lançamento atravessa',
  missing_days: 'Faltam vendas',
  unconfirmed_overlap: 'Período repetido',
  missing_value: 'Lançamento sem valor',
  incomplete_value: 'Faturamento a confirmar',
  no_revenue: 'Sem faturamento',
}

/** The reason in a cell of the table of cycles (§8.6). */
export const salesReasonShort = (reason: string | undefined): string => (reason && SHORT_REASONS[reason]) || 'Sem comparação'
