// The period CMV (Stock-Count 24), the CMV by closed cycle and the cycle notice of the overview
// (Stock-Count 32 §10.1, §10.5 and §10.7).
import type { Cycle, CycleRevision } from '@/features/stock-count/schemas/cmv.schema'
import { addDecimal, compareDecimal, formatMoney } from '@/shared/utils/decimal'
import { OPERATIONAL_DAY_START_HOUR, WEEKDAY_SHORT } from '@/features/stock-count/constants'
import {
  addDays,
  calendar,
  formatDate,
  localDay,
  weekdayDay,
} from './days'
import { instantTime } from './executions'

export type CmvMode = 'dia' | 'semana' | 'quinzena' | 'mes' | 'livre'
export interface CmvPeriod {
  start: string
  end: string
}

const MONTHS = ['Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho', 'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro']

/** The operational day of an instant: the local day of São Paulo, turning at 4 a.m. (131). */
export function operationalDay(instant: Date): string {
  return localDay(new Date(instant.getTime() - OPERATIONAL_DAY_START_HOUR * 3_600_000))
}

/** Days from start to end, both included. */
export const daysBetween = (start: string, end: string): number => Math.round((calendar(end).getTime() - calendar(start).getTime()) / 86_400_000) + 1

const lastOfMonth = (day: string): string => {
  const date = calendar(`${day.slice(0, 7)}-01`)
  date.setUTCMonth(date.getUTCMonth() + 1, 0)
  return date.toISOString().slice(0, 10)
}

/** The fixed period that holds a day: the day, the week (Monday to Sunday), the fortnight (1–15, 16–end) or the month. */
export function periodOf(mode: Exclude<CmvMode, 'livre'>, day: string): CmvPeriod {
  if (mode === 'dia') return { start: day, end: day }
  if (mode === 'semana') {
    const monday = addDays(day, -((calendar(day).getUTCDay() + 6) % 7))
    return { start: monday, end: addDays(monday, 6) }
  }
  const month = day.slice(0, 7)
  if (mode === 'quinzena') return Number(day.slice(8)) <= 15 ? { start: `${month}-01`, end: `${month}-15` } : { start: `${month}-16`, end: lastOfMonth(day) }
  return { start: `${month}-01`, end: lastOfMonth(day) }
}

/** The period before (‹) or after (›) the one shown. */
export function shiftPeriod(mode: Exclude<CmvMode, 'livre'>, period: CmvPeriod, direction: -1 | 1): CmvPeriod {
  return periodOf(mode, direction < 0 ? addDays(period.start, -1) : addDays(period.end, 1))
}

/** "29/11/2026", "23/11 a 29/11/2026" or "Novembro de 2026". */
export function periodLabel(mode: CmvMode, period: CmvPeriod): string {
  const short = (day: string) => `${day.slice(8, 10)}/${day.slice(5, 7)}`
  const full = (day: string) => `${short(day)}/${day.slice(0, 4)}`
  if (mode === 'mes') return `${MONTHS[Number(period.start.slice(5, 7)) - 1]} de ${period.start.slice(0, 4)}`
  if (period.start === period.end) return full(period.start)
  return period.start.slice(0, 4) === period.end.slice(0, 4) ? `${short(period.start)} a ${full(period.end)}` : `${full(period.start)} a ${full(period.end)}`
}

/** "Seg 23": a day of the chart and of the table. */
export const cmvDayLabel = (day: string): string => `${WEEKDAY_SHORT[calendar(day).getUTCDay()]} ${day.slice(8, 10)}`

/** "Ter 24/11" for the dica of a bar. */
export const cmvDayTitle = (day: string): string => weekdayDay(day)

/** What the day adds beyond the known part: the prorated or estimated rest, in R$. */
export const cmvRest = (value: string, known: string | null): string =>
  addDecimal(value, known ? (known.startsWith('-') ? known.slice(1) : `-${known}`) : '0', 2)

/** The seal of a day in "Dia a dia" (G03 to G05): estimated, a known part with a rest, or only prorated. */
export function cmvDaySeal(day: { status: string; value: string | null; known: string | null }): 'Estimado' | 'Parte conhecida' | 'Rateado' | null {
  if (day.value === null) return null
  if (day.status === 'estimated') return 'Estimado'
  const known = day.known !== null && compareDecimal(day.known, '0') !== 0
  const rest = compareDecimal(cmvRest(day.value, day.known), '0') !== 0
  if (known && rest) return 'Parte conhecida'
  return rest ? 'Rateado' : null
}

// --- the CMV by closed cycle (Stock-Count 32 §10.5 and §10.7) -----------------------------------------

/** "22/11 22:40": the cut of a closing, as the table of cycles shows it. */
export const cycleStamp = (instant: string): string => `${formatDate(instant).slice(0, 5)} ${instantTime(instant)}`

/** "22/11 22:40 a 29/11 22:48". */
export const cycleSpan = (cycle: Pick<Cycle, 'start' | 'end'>): string => `${cycleStamp(cycle.start.cut_at)} a ${cycleStamp(cycle.end.cut_at)}`

/** "06/12", the day of an instant in São Paulo. */
export const shortDate = (instant: string): string => formatDate(instant).slice(0, 5)

/** "22/11 a 29/11", the days of a cycle, without the time (G06n). */
export const cycleDates = (cycle: Pick<Cycle, 'start' | 'end'>): string => `${shortDate(cycle.start.cut_at)} a ${shortDate(cycle.end.cut_at)}`

/** "30/11/2026", a day of the period (G06n). */
export const dayDate = (day: string): string => `${day.slice(8, 10)}/${day.slice(5, 7)}/${day.slice(0, 4)}`

/** ADR-003 §8 (1): shown only in a cycle with a partial count (Stock-Count 32 D3). */
export const CYCLE_PARTIAL_NOTE =
  'Este ciclo teve contagem parcial. Com custo médio, a parcial muda o custo das saídas seguintes, e o valor do ciclo pode ser diferente do que seria sem ela. A conta (saldo inicial + entradas − saldo final) continua fechando.'

/** What changed, after "O ciclo de ... (CT-NNNN)": the reversal, the reversed closing or the item that moved (Q2A). */
export function cycleRevisionTail(revision: CycleRevision): string {
  const reason = revision.reason ? `: ${revision.reason}` : ''
  if (revision.kind === 'closing_reversed') return `teve o fechamento estornado${reason}`
  if (revision.kind === 'changed_since_validation') return `mudou desde a validação${revision.item ? ` (${revision.item.name})` : ''}${reason}`
  return `foi corrigido por estorno${revision.item ? ` de ${revision.item.name}` : ''}${reason}`
}

/** The revision that counts for the chip "Revisado em {data}": the latest one (they come oldest first). */
export const lastRevision = (cycle: Pick<Cycle, 'revisions'>): CycleRevision | null => cycle.revisions[cycle.revisions.length - 1] ?? null

/** G06n: "O ciclo de 22/11 a 29/11 foi revisado em 06/12." and, below it, what changed. */
export function cycleRevisionNotice(cycle: Cycle): { title: string; text: string } | null {
  const last = lastRevision(cycle)
  if (!last) return null
  const tails = cycle.revisions.map(cycleRevisionTail).join('; ')
  // "Era R$ ..": only when the API gives the difference since the validation (changed_since_validation)
  const changed = cycle.revisions.filter((revision) => revision.kind === 'changed_since_validation' && revision.value !== null)
  const moved = changed.reduce((sum, revision) => addDecimal(sum, revision.value!, 2), '0.00')
  const was = changed.length > 0 ? ` Era ${formatMoney(addDecimal(cycle.total, moved.startsWith('-') ? moved.slice(1) : `-${moved}`, 2))} na validação.` : ''
  const sentence = tails.charAt(0).toUpperCase() + tails.slice(1)
  return { title: `O ciclo de ${cycleDates(cycle)} foi revisado em ${shortDate(last.at)}.`, text: `${sentence}.${was}` }
}

/** Share of the CMV of the cycle, in percent with one place; 0 when the cycle has no CMV. */
export function cmvShare(value: string, total: string): number {
  const base = Number(total)
  return base > 0 ? Math.max(Math.min((Number(value) / base) * 100, 100), 0) : 0
}
/** Monday of the week of a calendar day (the reference of the cycle, decision 142). */
function mondayOf(day: string): string {
  const offset = (calendar(day).getUTCDay() + 6) % 7
  return addDays(day, -offset)
}

/**
 * The cycle notice of the overview (Stock-Count 32 §10.1, E01n): shown when the last complete count is
 * before the Monday of this week. `null` when this week's cycle already closed or there is no count yet.
 */
export function cycleNoticeText(lastCompleteAt: string | null, today: string): { title: string; text: string } | null {
  if (!lastCompleteAt) return null
  const lastDay = localDay(new Date(lastCompleteAt))
  if (lastDay >= mondayOf(today)) return null
  const days = Math.round((calendar(today).getTime() - calendar(lastDay).getTime()) / 86_400_000)
  return {
    title: `O ciclo da semana ainda não fechou: a última contagem completa foi há ${days} ${days === 1 ? 'dia' : 'dias'}.`,
    text: 'Uma contagem completa de todos os insumos fecha o ciclo. O CMV fechado só aparece no relatório depois disso.',
  }
}

// --- the rings of the "CMV do ciclo" card (Stock-Count 34 §12) ---------------------------------------
// Only the geometry is calculated here (fractions of the turn); every value shown is the text of the API.

export type RingTone = 'cmv' | 'stock' | 'unexplained' | 'sales' | 'production' | 'adjustments' | 'losses' | 'others'

/** An arc of the ring, as fractions of the turn (0 = 12 o'clock, clockwise). Drawing only. */
export interface RingArc {
  key: string
  from: number
  to: number
  tone: RingTone
}

/** A line of the legend. `value` as the API sends it (text); null shows "–". */
export interface RingLegendLine {
  key: string
  label: string
  value: string | null
  tone: RingTone | 'purchases' | 'muted'
  /** Below the divider: lowers the CMV, shown with "−" and no arc. */
  reduces: boolean
  /** Shown without its sign ("R$ 510,00"): the cost adjustment; the sign is in the equation (Stock-Count 43). */
  absolute?: boolean
}

/** A cost adjustment in the cycle or in one of its items (Stock-Count 43 §6). */
export function hasCostAdjustment(value: Pick<Cycle, 'cost_adjustments_value'>): boolean {
  return compareDecimal(value.cost_adjustments_value, '0') !== 0
}

/** Money without its sign, as the user chose for the cost adjustment: "-510.00" → "R$ 510,00". */
export function absoluteMoney(value: string): string {
  return formatMoney(value.replace(/^-/, ''))
}

/** A cost adjustment that lowered the stock value: the equation subtracts it (Stock-Count 43). */
export function lowersStock(value: Pick<Cycle, 'cost_adjustments_value'>): boolean {
  return compareDecimal(value.cost_adjustments_value, '0') < 0
}

export interface StockRing {
  drawable: boolean
  arcs: RingArc[]
  /** The final stretch of the stock ring; `under` is where the CMV slice ends. */
  purchases: { from: number; to: number; under: number } | null
  legend: RingLegendLine[]
}

/** The viewBox of the ring is a square of twice the outer radius (G01i-1: 184 px, 30 px thick). */
export const RING_OUTER = 92
export const RING_INNER = 62

const ringPoint = (fraction: number, radius: number): string => {
  const angle = 2 * Math.PI * fraction - Math.PI / 2
  const round = (value: number) => Math.round(value * 1000) / 1000
  return `${round(RING_OUTER + radius * Math.cos(angle))} ${round(RING_OUTER + radius * Math.sin(angle))}`
}

/** An annular sector. A full turn cannot be one arc in SVG: the ring splits it in two. */
export function ringArcPath(from: number, to: number): string {
  const large = to - from > 0.5 ? 1 : 0
  return [
    `M ${ringPoint(from, RING_OUTER)}`,
    `A ${RING_OUTER} ${RING_OUTER} 0 ${large} 1 ${ringPoint(to, RING_OUTER)}`,
    `L ${ringPoint(to, RING_INNER)}`,
    `A ${RING_INNER} ${RING_INNER} 0 ${large} 0 ${ringPoint(from, RING_INNER)}`,
    'Z',
  ].join(' ')
}

export function stockRing(cycle: Cycle): StockRing {
  const stock = Number(cycle.stock_value)
  const total = Number(cycle.total)
  // A CMV below zero, or a cycle without stock, does not fit in a ring of parts (D5)
  const drawable = stock > 0 && cycle.stock_cmv_percent !== null && total >= 0 && total <= stock
  const spent = drawable ? total / stock : 0
  const arcs: RingArc[] = [
    { key: 'cmv', from: 0, to: spent, tone: 'cmv' as const },
    { key: 'stock', from: spent, to: 1, tone: 'stock' as const },
  ]
  // The purchases are the last part of the stock of the cycle, after the opening and the adjustment
  const purchases =
    drawable && Number(cycle.entries_value) > 0
      ? { from: Math.min(Math.max((stock - Number(cycle.entries_value)) / stock, 0), 1), to: 1, under: spent }
      : null
  return {
    drawable,
    arcs: drawable ? arcs.filter((arc) => arc.to > arc.from) : [],
    purchases,
    legend: [
      { key: 'cmv', label: 'CMV', value: cycle.total, tone: 'cmv', reduces: false },
      { key: 'stock', label: 'Estoque final', value: cycle.closing_value, tone: 'stock', reduces: false },
      { key: 'purchases', label: 'Compras', value: cycle.entries_value, tone: 'purchases', reduces: false },
      { key: 'opening', label: 'Estoque inicial', value: cycle.opening_value, tone: 'muted', reduces: false },
      ...(hasCostAdjustment(cycle)
        ? [{ key: 'adjustment', label: 'Ajuste de custo', value: cycle.cost_adjustments_value, tone: 'muted' as const, reduces: false, absolute: true }]
        : []),
    ],
  }
}

/** The order of the frame, with "Outros" last before "Vendas" (D2). */
const COMPOSITION_PARTS = [
  { key: 'unexplained', label: 'Não explicado' },
  { key: 'production', label: 'Produção' },
  { key: 'adjustments', label: 'Ajustes' },
  { key: 'losses', label: 'Perdas' },
  { key: 'others', label: 'Outros' },
] as const

export function cmvComposition(cycle: Cycle): { arcs: RingArc[]; legend: RingLegendLine[] } {
  const above: RingLegendLine[] = []
  const below: RingLegendLine[] = []
  const slices: { key: string; tone: RingTone; value: number }[] = []
  const { composition } = cycle
  if (compareDecimal(composition.surpluses, '0') > 0) {
    below.push({ key: 'surpluses', label: 'Sobras', value: composition.surpluses, tone: 'muted', reduces: true })
  }
  for (const { key, label } of COMPOSITION_PARTS) {
    const value = composition[key]
    const sign = compareDecimal(value, '0')
    if (sign < 0) below.push({ key, label, value: value.slice(1), tone: key, reduces: true })
    else if (sign > 0 || key !== 'others') above.push({ key, label, value, tone: key, reduces: false })
    if (sign > 0) slices.push({ key, tone: key, value: Number(value) })
  }
  // What the sales expected (sales decision 221): null while they are not read, shown as "–" without a slice
  above.push({ key: 'sales', label: 'Vendas', value: composition.sales, tone: 'sales', reduces: false })
  if (composition.sales !== null && compareDecimal(composition.sales, '0') > 0) {
    // After "Não explicado", the first slice
    const at = slices[0]?.key === 'unexplained' ? 1 : 0
    slices.splice(at, 0, { key: 'sales', tone: 'sales', value: Number(composition.sales) })
  }

  // The ring shows what went out; each slice is its share of the positive parts
  const sum = slices.reduce((total, slice) => total + slice.value, 0)
  let reached = 0
  const arcs = slices.map(({ key, tone, value }) => {
    const from = reached / sum
    reached += value
    return { key, tone, from, to: reached / sum }
  })
  return { arcs, legend: [...above, ...below] }
}
