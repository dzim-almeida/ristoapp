// Which notices the page shows, and what they say (Dashboard 09 §6)
import type { RouteLocationNamedRaw } from 'vue-router'

import { ROUTES } from '../constants'
import type { Cmv, SelectedPeriod } from '../types'
import { dayRange, plural, shortDate } from './format'
import { periodInSentence } from './period'

export interface PeriodAlert {
  key: 'open' | 'first_count' | 'excluded' | 'sales'
  tone: 'neutral' | 'warning'
  title: string
  lines: string[]
  action?: Pick<RouteLocationNamedRaw, 'params' | 'query' | 'state'> & { label: string; name: string }
}

type Sales = NonNullable<Cmv['sales']>
type Posting = Sales['crossing_postings'][number]

const MAX_CODES = 3
const HIDDEN = 'Por isso, o CMV % e o gasto acima do previsto não aparecem.'
const PERIOD_CMV = { label: 'Ver CMV por período', name: ROUTES.periodCmv }

/** "a", "a e b", "a, b e c". */
const joined = (parts: string[]): string => (parts.length < 2 ? parts.join('') : `${parts.slice(0, -1).join(', ')} e ${parts.at(-1)}`)

/** Up to three codes: "VD-1, VD-2, VD-3 e mais 2". */
function codes(rows: { code: string }[]): string {
  const shown = rows.slice(0, MAX_CODES).map((row) => row.code)
  return joined(rows.length > MAX_CODES ? [...shown, `mais ${rows.length - MAX_CODES}`] : shown)
}

const openPosting = (posting: Posting) => ({ label: 'Ver lançamento', name: ROUTES.posting, params: { postingId: posting.id } })

function excludedAlert(excluded: SelectedPeriod['excluded']): PeriodAlert {
  const cycles = excluded.reduce((sum, stretch) => sum + stretch.cycles, 0)
  const amount = cycles === 1 ? 'Um ciclo ficou' : `${cycles === 2 ? 'Dois' : cycles} ciclos ficaram`
  const newest = excluded.flatMap((stretch) => stretch.counts).sort((a, b) => b.day.localeCompare(a.day))[0]
  return {
    key: 'excluded',
    tone: 'warning',
    title: `${amount} fora dos dados`,
    lines: excluded.map(({ start_day: start, end_day: end, counts }) => {
      const missing = counts.map(
        ({ missing_items: items, day }) => `${plural(items, 'insumo não foi contado', 'insumos não foram contados')} em ${shortDate(day)}`,
      )
      return `De ${dayRange(start, end)}: ${joined(missing)}.`
    }),
    ...(newest ? { action: { label: 'Ver contagem', name: ROUTES.countResult, params: { executionId: newest.id } } } : {}),
  }
}

type SalesText = Pick<PeriodAlert, 'title' | 'lines' | 'action'>

const MAX_STRETCHES = 3

/** Which days lack sales; the button opens the posting already with the first stretch of them. */
function missingText({ missing_days: stretches, missing_days_count: count }: Sales): SalesText {
  const title = `Faltam vendas de ${plural(count, 'dia', 'dias')}`
  const lines = ['O CMV % e o gasto acima do previsto aparecem quando todas forem lançadas.']
  const [first] = stretches
  if (!first) return { title, lines, action: { label: 'Lançar vendas', name: ROUTES.newPosting } }

  const nameOf = ({ start, end }: typeof first): string => (start === end ? shortDate(start) : dayRange(start, end))
  const names = stretches.slice(0, MAX_STRETCHES).map(nameOf)
  const more = stretches.length - MAX_STRETCHES
  const label = stretches.length > 1 ? nameOf(first) : count === 1 ? 'este dia' : 'estes dias'
  return {
    title: `${title}: ${joined(more > 0 ? [...names, `mais ${plural(more, 'período', 'períodos')}`] : names)}`,
    lines,
    action: { label: `Lançar ${label}`, name: ROUTES.newPosting, query: { de: first.start, ate: first.end } },
  }
}

function crossingText(postings: Posting[], { start_day: start, end_day: end }: SelectedPeriod): SalesText {
  const [first] = postings as [Posting]
  const action = openPosting(first)
  if (postings.length > 1) {
    return { title: `${postings.length} lançamentos de vendas cobrem dias de dois períodos`, lines: [`${codes(postings)}. ${HIDDEN}`], action }
  }
  // One that crosses a count between two cycles of the period is at neither end of it
  const edge =
    end && first.period_end > end
      ? `, e o período termina em ${shortDate(end)}`
      : start && first.period_start < start
        ? `, e o período começa em ${shortDate(start)}`
        : ''
  return {
    title: 'Um lançamento de vendas cobre dias de dois períodos',
    lines: [`Ele vai de ${dayRange(first.period_start, first.period_end)}${edge}. ${HIDDEN}`],
    action,
  }
}

/** The text of the first reason; null when the API sends it without what it names. */
function salesText(sales: Sales, selected: SelectedPeriod): SalesText | null {
  switch (sales.reasons[0]) {
    case 'missing_days':
      return missingText(sales)
    case 'crossing_posting':
      return sales.crossing_postings.length > 0 ? crossingText(sales.crossing_postings, selected) : null
    case 'sales_day_unconfirmed': {
      const [first] = sales.unconfirmed_closings
      if (!first) return null
      return {
        title: 'Falta confirmar o último dia de vendas',
        lines: [`Confirme em ${codes(sales.unconfirmed_closings)}. Depois disso, o CMV % e o gasto acima do previsto aparecem.`],
        // The result of the count opens the dialog of the sales day by itself
        action: { label: 'Confirmar o dia', name: ROUTES.countResult, params: { executionId: first.id }, state: { action: 'sales-day' } },
      }
    }
    case 'empty_window':
      return {
        title: 'Não há dia de vendas entre duas contagens',
        lines: ['Confira o último dia de vendas de cada uma. Sem isso, o CMV % e o gasto acima do previsto não aparecem.'],
        action: PERIOD_CMV,
      }
    case 'unconfirmed_overlap': {
      const [overlap] = sales.overlaps
      if (!overlap) return null
      return {
        title: 'Dois lançamentos de vendas têm dias em comum',
        lines: [`${overlap.first.code} e ${overlap.second.code}. Confirme que são vendas diferentes ou cancele um deles.`],
        action: openPosting(overlap.second),
      }
    }
    case 'missing_value': {
      const postings = sales.postings_without_value
      const [first] = postings
      if (!first) return null
      const many = postings.length > 1
      return {
        title: many ? `${postings.length} lançamentos estão sem valor de venda` : 'Um lançamento está sem valor de venda',
        lines: [`${codes(postings)} ${many ? 'não têm' : 'não tem'} valor em R$. Por isso, o CMV % não aparece. O gasto acima do previsto continua.`],
        action: openPosting(first),
      }
    }
    case 'incomplete_value': {
      const postings = sales.postings_incomplete_value
      const [first] = postings
      if (!first) return null
      const many = postings.length > 1
      return {
        title: many ? `${postings.length} lançamentos têm faturamento a confirmar` : 'Um lançamento tem faturamento a confirmar',
        lines: [
          `${codes(postings)} ${many ? 'têm' : 'tem'} produtos sem valor de venda. Confirme o faturamento ${many ? 'nos lançamentos' : 'no lançamento'} para ver o CMV %.`,
        ],
        action: openPosting(first),
      }
    }
    case 'no_revenue':
      return { title: 'Não houve vendas no período', lines: ['Todos os dias estão marcados como sem vendas. Por isso, o CMV % não aparece.'] }
    default:
      return null
  }
}

const UNKNOWN_REASON: SalesText = {
  title: 'As vendas do período estão incompletas',
  lines: ['O CMV % e o gasto acima do previsto não aparecem.'],
  action: PERIOD_CMV,
}

/**
 * At most one notice of each kind, in this order. The sales show only the first reason: the next one comes when it is
 * solved (D1). Never having posted sales is a choice, not something missing.
 */
export function periodAlerts(selected: SelectedPeriod, sales: Cmv['sales'] | undefined): PeriodAlert[] {
  const alerts: PeriodAlert[] = []
  if (selected.stage === 'open' && selected.start_day) {
    alerts.push({
      key: 'open',
      tone: 'neutral',
      title: `Dados desde ${shortDate(selected.start_day)}`,
      lines: ['Este ciclo ainda não fechou. Compras, vendas e perdas são parciais, e o CMV aparece depois da próxima contagem completa.'],
    })
  }
  if (selected.stage === 'first_count') {
    alerts.push({
      key: 'first_count',
      tone: 'neutral',
      title: 'Esta é a sua primeira contagem completa',
      lines: ['O CMV começa a ser calculado na próxima.'],
    })
  }
  if (selected.excluded.length > 0) alerts.push(excludedAlert(selected.excluded))
  if (sales?.status === 'incomplete') alerts.push({ key: 'sales', tone: 'warning', ...(salesText(sales, selected) ?? UNKNOWN_REASON) })
  return alerts
}

export interface NothingToShow {
  title: string
  description?: string
}

/**
 * Why a page has nothing for this period, or null when it has. `needsCycle`: what comes from the CMV exists only
 * after a cycle closes; purchases and dishes do not depend on it.
 */
export function nothingToShow(selected: SelectedPeriod, needsCycle = false): NothingToShow | null {
  if (selected.stage === 'empty') return { title: `Nenhum ciclo completo ${periodInSentence(selected)}.` }
  if (!needsCycle || selected.stage === 'closed') return null
  if (selected.stage === 'no_count') {
    return { title: 'Nenhuma contagem completa', description: 'Faça uma contagem completa para começar a acompanhar o CMV.' }
  }
  const [alert] = periodAlerts({ ...selected, excluded: [] }, null)
  return alert ? { title: alert.title, description: alert.lines[0] } : null
}
