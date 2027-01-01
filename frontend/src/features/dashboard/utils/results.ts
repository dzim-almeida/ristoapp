// The result of each cycle in words: the columns of the chart, the lines of the table and why a CMV % is missing (Dashboard 14)
import { compareDecimal } from '@/shared/utils/decimal'

import type { Cmv, SelectedPeriod } from '../types'
import { dayRange, monthName, monthShort, percent, plural, shortDate, wholeMoney } from './format'

export type Results = NonNullable<Cmv['results']>
export type CycleResult = Results['cycles'][number]
type SumResult = Results['total']
type Period = SelectedPeriod['period']

const MONTHS_IN_TABLE = 12
const DAY = 86_400_000

const isCycle = (row: CycleResult | Results['months'][number]): row is CycleResult => 'count' in row

// --- Why a CMV % is missing (§4.1) -----------------------------------------------------------------

export interface Gap {
  /** In the chart. */
  text: string
  /** In the table. */
  short: string
}

const UNKNOWN: Gap = { text: 'Vendas incompletas', short: 'Sem comparação' }

/** By the first reason of the API, as the notice of the page. */
const SALES_GAPS: Record<string, (sales: NonNullable<CycleResult['sales']>) => Gap> = {
  missing_days: ({ missing_days: ranges }) => {
    const days = ranges.reduce((sum, { start, end }) => sum + (Date.parse(end) - Date.parse(start)) / DAY + 1, 0)
    return { text: `Faltam vendas de ${plural(days, 'dia', 'dias')}`, short: 'Faltam vendas' }
  },
  crossing_posting: ({ crossing_postings: [posting], end }) => {
    const edge = !posting || !end || posting.period_end > end ? 'fim' : 'começo'
    return { text: `Um lançamento cruza o ${edge} do período`, short: 'Lançamento cruza' }
  },
  sales_day_unconfirmed: () => ({ text: 'Dia de vendas não confirmado', short: 'Dia não confirmado' }),
  empty_window: () => ({ text: 'Sem dia de vendas entre as contagens', short: 'Sem dia de venda' }),
  unconfirmed_overlap: () => ({ text: 'Dois lançamentos com dias em comum', short: 'Período repetido' }),
  missing_value: () => ({ text: 'Um lançamento está sem valor', short: 'Lançamento sem valor' }),
  incomplete_value: () => ({ text: 'Faturamento a confirmar', short: 'Faturamento a confirmar' }),
  no_revenue: () => ({ text: 'Nenhuma venda no ciclo', short: 'Sem faturamento' }),
}

/** null when nothing is missing. The count comes before the sales: without it there is no CMV at all. */
export function cycleGap({ excluded, missing_at: incomplete, count, cmv_percent: value, sales }: CycleResult): Gap | null {
  if (excluded) {
    if (incomplete?.id !== count.id) return { text: 'Começa na contagem incompleta', short: 'Fora dos dados' }
    const items = plural(incomplete.missing_items, 'insumo não contado', 'insumos não contados')
    return { text: `${items} em ${shortDate(incomplete.day)}`, short: 'Incompleta' }
  }
  if (value !== null) return null
  const reason = sales?.reasons[0]
  return sales && reason && Object.hasOwn(SALES_GAPS, reason) ? SALES_GAPS[reason]!(sales) : UNKNOWN
}

// --- The chart -------------------------------------------------------------------------------------

export interface ResultColumn {
  key: string
  month: string
  previous: boolean
  cmv: string | null
  cmvPercent: string | null
  forecastPercent: string | null
  /** null: nothing to say of a column without a value. */
  gap: string | null
  /** Under the column: the whole name, the short one for a narrow column, and a second line. */
  name: string
  shortName: string
  /** The code of the count or, in R$, the days: the cycles do not last the same. */
  note: string
}

export function resultColumns(results: Results): ResultColumn[] {
  const money = results.chart_unit === 'money'
  const rows = results.chart_by === 'month' ? results.months : results.cycles
  return rows.map((row) => {
    const values = { month: row.month, previous: row.previous, cmv: row.cmv, cmvPercent: row.cmv_percent, forecastPercent: row.forecast_percent }
    if (!isCycle(row)) {
      const name = monthShort(row.month)
      return { ...values, key: row.month, gap: money || row.cmv_percent !== null ? null : UNKNOWN.text, name, shortName: name, note: plural(row.cycles, 'ciclo', 'ciclos') }
    }
    return {
      ...values,
      key: row.count.id,
      // In R$ the bar needs only the CMV: the sales it lacks are not missing in the chart
      gap: money && row.cmv !== null ? null : (cycleGap(row)?.text ?? null),
      name: dayRange(row.start_day, row.end_day),
      shortName: shortDate(row.end_day),
      note: money ? plural(row.days, 'dia', 'dias') : row.count.code,
    }
  })
}

export interface ResultGroup {
  /** Columns, the last one out. */
  from: number
  to: number
  name: string
  /** For a group too narrow for its name. */
  short: string
  previous: boolean
  shaded: boolean
}

/** The months over the columns. The period before is shaded; without one, every other month is. */
export function resultGroups(columns: ResultColumn[], period?: Period): ResultGroup[] {
  const compared = columns.some(({ previous }) => previous)
  const groups: ResultGroup[] = []
  columns.forEach(({ month, previous }, index) => {
    const last = groups.at(-1)
    const before = columns[index - 1]
    if (last && before?.month === month && before.previous === previous) last.to = index + 1
    else groups.push({ from: index, to: index + 1, name: monthName(month), short: monthShort(month), previous, shaded: false })
  })
  groups.forEach((group, index) => (group.shaded = compared ? group.previous : groups.length > 1 && index % 2 === 0))

  if (period !== 'last_cycle' || columns.length > 2) return groups
  // "Último ciclo" compares two cycles, and not two months (frame 2)
  return columns.map(({ previous, month }, index) => ({
    from: index, to: index + 1, name: previous ? 'Ciclo anterior' : 'Último ciclo', short: monthShort(month), previous, shaded: previous,
  })) // prettier-ignore
}

/** The chart in one sentence, for who does not see it; the table has every number. */
export function resultSummary(results: Results): string {
  const money = results.chart_unit === 'money'
  const values = resultColumns(results).flatMap((column) => {
    const value = money ? column.cmv : column.cmvPercent
    if (value === null) return []
    const when = results.chart_by === 'month' ? monthName(column.month).toLowerCase() : column.shortName
    return [`${money ? wholeMoney(value) : percent(value)} em ${when}`]
  })
  if (!values.length) return ''
  return `${money ? 'CMV' : 'CMV %'} de ${values.length > 1 ? `${values[0]} a ${values.at(-1)}` : values[0]}.`
}

// --- The table (§6) --------------------------------------------------------------------------------

export interface ResultLine {
  key: string
  kind: 'cycle' | 'month' | 'total'
  name: string
  detail: string
  /** Only of a cycle. */
  days: number | null
  countId: string | null
  stock: string
  cmv: string
  cmvPercent: string
  /** The part of the CMV over the forecast or, muted, why there is none. */
  above: { text: string; muted: boolean }
  /** Under the CMV on a phone. */
  phone: string
}

/** "10,7% do CMV"; "3,1% abaixo". */
export function aboveForecast(value: string | null): string {
  if (value === null) return '—'
  return compareDecimal(value, '0') < 0 ? `${percent(value.replace('-', ''))} abaixo` : `${percent(value)} do CMV`
}

const phoneNote = (value: string | null, otherwise: string): string => (value === null ? otherwise : `CMV ${percent(value)}`)

function sumLine(kind: 'month' | 'total', name: string, row: SumResult, money: boolean): ResultLine {
  return {
    key: kind === 'total' ? kind : name,
    kind,
    name,
    detail: plural(row.cycles, 'ciclo', 'ciclos'),
    days: null,
    countId: null,
    stock: wholeMoney(row.stock_value),
    cmv: wholeMoney(row.cmv),
    cmvPercent: percent(row.cmv_percent),
    above: { text: aboveForecast(row.above_forecast_percent), muted: row.above_forecast_percent === null },
    phone: money ? '' : phoneNote(row.cmv_percent, 'Sem CMV %'),
  }
}

/** A month where every cycle was left out: the API has no sum of it. */
const emptyMonth = (name: string): ResultLine => ({
  key: name, kind: 'month', name, detail: 'sem ciclo', days: null, countId: null, stock: '—', cmv: '—', cmvPercent: '—', above: { text: '—', muted: true }, phone: '',
}) // prettier-ignore

function cycleLine(row: CycleResult, money: boolean): ResultLine {
  const gap = cycleGap(row)
  const days = plural(row.days, 'dia', 'dias')
  return {
    key: row.count.id,
    kind: 'cycle',
    name: `${row.count.code} · ${shortDate(row.count.day)}`,
    detail: dayRange(row.start_day, row.end_day),
    days: row.days,
    countId: row.count.id,
    stock: wholeMoney(row.stock_value),
    cmv: wholeMoney(row.cmv),
    cmvPercent: percent(row.cmv_percent),
    above:
      row.above_forecast_percent === null
        ? { text: gap?.short ?? '—', muted: true }
        : { text: aboveForecast(row.above_forecast_percent), muted: false },
    phone: money ? (row.excluded ? gap!.short : days) : phoneNote(row.cmv_percent, gap?.short ?? '—'),
  }
}

/** Only the period, the newest first; with more than one month, each one opens with its sum and the last line is the total. */
export function resultLines(results: Results, period?: Period): ResultLine[] {
  const money = results.chart_unit === 'money'
  const total = sumLine('total', period === 'year' ? 'Total do ano' : 'Total', results.total, money)
  const months = results.months.filter(({ previous }) => !previous).reverse()
  if (results.chart_by === 'month') {
    return [...months.slice(0, MONTHS_IN_TABLE).map((row) => sumLine('month', monthName(row.month), row, money)), total]
  }

  const cycles = results.cycles.filter(({ previous }) => !previous).reverse()
  const names = [...new Set(cycles.map(({ month }) => month))]
  // Without the sums there is only one month with a closed cycle: nothing to group
  if (names.length < 2 || !months.length) return cycles.map((row) => cycleLine(row, money))
  return [
    ...names.flatMap((month) => {
      const row = months.find((each) => each.month === month)
      const inside = cycles.filter((cycle) => cycle.month === month).map((cycle) => cycleLine(cycle, money))
      return [row ? sumLine('month', monthName(month), row, money) : emptyMonth(monthName(month)), ...inside]
    }),
    total,
  ]
}

/**
 * The CMV % of the whole period, for the card of the CMV. With sales missing the API still sums the cycles that have
 * them: beside the CMV of every cycle that number would be wrong, so there is none.
 */
export function cmvOfRevenue({ results, sales }: Pick<Cmv, 'results' | 'sales'>): string | null {
  if (!results || sales?.status !== 'complete') return null
  const { cycles, cycles_with_revenue: compared, cmv_percent: value } = results.total
  return compared === cycles && value !== null && compareDecimal(value, '0') >= 0 ? value : null
}

/** Under the table, each one only when it is true (§7). */
export function resultNotes({ chart_by: by, chart_unit: unit, months, total }: Results, sales: Cmv['sales']): string[] {
  const notes: string[] = []
  if (by === 'month' && months.filter(({ previous }) => !previous).length > MONTHS_IN_TABLE) {
    notes.push(`A tabela mostra os ${MONTHS_IN_TABLE} meses mais novos. O total soma todos.`)
  }
  if (unit === 'money') return notes
  if (total.cycles_with_revenue > 0 && total.cycles_with_revenue < total.cycles) {
    notes.push(`CMV % com as vendas de ${total.cycles_with_revenue} de ${plural(total.cycles, 'ciclo', 'ciclos')}.`)
  }
  if (sales && sales.ignored_products + sales.missing_cost_products > 0) {
    notes.push('O gasto acima do previsto pode estar maior que o real: há produtos ignorados ou pratos sem custo completo nas vendas.')
  }
  return notes
}
