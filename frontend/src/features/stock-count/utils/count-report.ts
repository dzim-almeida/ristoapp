// The charts of the count report (Stock-Count 67 §6): rankings, groups, consumption and history, from the
// values of the API. Sums go through addDecimal; Number is used only to size a bar.
import type { ReportItem } from '@/features/stock-count/schemas/report.schema'
import type { ExecutionListEntry, ResultItem } from '@/features/stock-count/types'
import { addDecimal, compareDecimal, formatDecimal } from '@/shared/utils/decimal'

/** The longest list of a block: ten rows. */
export const REPORT_TOP = 10
/** The counts before this one in the accuracy history: eight columns with it. */
export const PREVIOUS_COUNTS = 7

const isZero = (value: string): boolean => compareDecimal(value, '0') === 0
const magnitude = (value: string): string => value.replace(/^-/, '')
const byName = (a: string, b: string): number => a.localeCompare(b, 'pt-BR')

/** The size of a bar: the share of the largest one, 0 to 1. A value below zero has no bar. */
export function barShare(value: string, max: number): number {
  return max > 0 ? Math.min(Math.max(Number(value) / max, 0), 1) : 0
}

// --- block 1: the largest differences ----------------------------------------------------------------

export type ValuedResultItem = ResultItem & { estimated_value: string }

const valued = (item: ResultItem): item is ValuedResultItem => typeof item.estimated_value === 'string'

/** The largest shortages or surpluses in R$; an item without cost has no value to rank. */
export function topDifferences(items: ResultItem[], side: 'shortage' | 'surplus'): ValuedResultItem[] {
  const sign = side === 'shortage' ? -1 : 1
  return items
    .filter(valued)
    .filter((item) => compareDecimal(item.estimated_value, '0') === sign)
    .sort((a, b) => compareDecimal(magnitude(b.estimated_value), magnitude(a.estimated_value)) || byName(a.item.name, b.item.name))
    .slice(0, REPORT_TOP)
}

export const hasDifference = (item: ResultItem): boolean => !isZero(item.difference)

/** The items with a difference that no value of the report shows. */
export const differencesWithoutCost = (items: ResultItem[]): number => items.filter((item) => hasDifference(item) && !valued(item)).length

// --- block 2: where the difference is ------------------------------------------------------------------

export interface DifferenceRow {
  key: string
  name: string
  items: number
  withDifference: number
  recounted: number
  /** With a difference that the two values below do not have. */
  withoutCost: number
  /** Without sign, so both bars grow the same way. */
  shortage: string
  surplus: string
}

export interface DifferencePlaces {
  /** Empty for a count without groups. */
  groups: DifferenceRow[]
  categories: DifferenceRow[]
  /** Items in more than one group: each counts in every group of it, so the groups never add up to the count. */
  inManyGroups: number
  recounted: number
  items: number
}

const NO_GROUP = { id: 'none', name: 'Sem grupo' }

function rowsBy(items: ResultItem[], placesOf: (item: ResultItem) => { id: string; name: string }[]): DifferenceRow[] {
  const rows = new Map<string, DifferenceRow>()
  for (const item of items) {
    for (const place of placesOf(item)) {
      const row = rows.get(place.id) ?? { key: place.id, name: place.name, items: 0, withDifference: 0, recounted: 0, withoutCost: 0, shortage: '0.00', surplus: '0.00' }
      const value = item.estimated_value ?? '0'
      const side = value.startsWith('-') ? 'shortage' : 'surplus'
      row.items += 1
      if (hasDifference(item)) row.withDifference += 1
      if (item.recount_count > 0) row.recounted += 1
      if (hasDifference(item) && !valued(item)) row.withoutCost += 1
      row[side] = addDecimal(row[side], magnitude(value), 2)
      rows.set(place.id, row)
    }
  }
  const total = (row: DifferenceRow) => addDecimal(row.shortage, row.surplus, 2)
  return [...rows.values()].sort((a, b) => compareDecimal(total(b), total(a)) || b.withDifference - a.withDifference || byName(a.name, b.name))
}

export function differencePlaces(items: ResultItem[]): DifferencePlaces {
  const grouped = items.some((item) => item.groups.length > 0)
  return {
    groups: grouped ? rowsBy(items, (item) => (item.groups.length > 0 ? item.groups : [NO_GROUP])) : [],
    categories: rowsBy(items, (item) => [{ id: item.item.category, name: item.item.category }]),
    inManyGroups: items.filter((item) => item.groups.length > 1).length,
    recounted: items.filter((item) => item.recount_count > 0).length,
    items: items.length,
  }
}

// --- block 3: consumption and losses -----------------------------------------------------------------

export type ComparedItem = ReportItem & { unexplained_value: string }

export interface ConsumptionSummary {
  /** Every comparable item, the largest unexplained value first. */
  compared: ComparedItem[]
  /** Left out of the comparison: straight to a dish (118), no production to estimate, no average cost. */
  direct: number
  withoutEstimate: number
  withoutCost: number
  losses: ReportItem[]
  lossesTotal: string
}

export function consumptionSummary(items: ReportItem[]): ConsumptionSummary {
  const compared: ComparedItem[] = []
  let direct = 0
  let withoutEstimate = 0
  let withoutCost = 0
  for (const item of items) {
    // Nothing left and nothing was expected to leave: there is no comparison to miss
    if (isZero(item.real) && isZero(item.estimated) && isZero(item.losses)) continue
    if (item.cost_missing) withoutCost += 1
    else if (!item.judged || item.unexplained_value === null) direct += 1
    else if (compareDecimal(item.estimated, '0') <= 0) withoutEstimate += 1
    else compared.push({ ...item, unexplained_value: item.unexplained_value })
  }
  compared.sort((a, b) => compareDecimal(magnitude(b.unexplained_value), magnitude(a.unexplained_value)) || byName(a.item.name, b.item.name))
  return {
    compared,
    direct,
    withoutEstimate,
    withoutCost,
    losses: items
      .filter((item) => compareDecimal(item.losses_value, '0') > 0)
      .sort((a, b) => compareDecimal(b.losses_value, a.losses_value) || byName(a.item.name, b.item.name)),
    lossesTotal: items.reduce((sum, item) => addDecimal(sum, item.losses_value, 2), '0.00'),
  }
}

// --- block 4: the accuracy over the counts -------------------------------------------------------------

export type MeasuredCount = ExecutionListEntry & { accuracy: string }

/** The cut as the backend reads it: a count sent before the column existed has only the submission. */
export const countCut = (count: Pick<ExecutionListEntry, 'cut_at' | 'submitted_at' | 'created_at'>): string => count.cut_at ?? count.submitted_at ?? count.created_at

/** A count validated before the column existed is partial, as in the report of the backend. */
export const countCompleteness = (count: Pick<ExecutionListEntry, 'completeness'>): 'complete' | 'partial' => count.completeness ?? 'partial'

/** The counts before this one that compare with it: validated, not reversed, of the same kind; oldest first. */
export function previousCounts(current: ExecutionListEntry, counts: ExecutionListEntry[]): MeasuredCount[] {
  const at = (count: ExecutionListEntry) => new Date(countCut(count)).getTime()
  return counts
    .filter((count): count is MeasuredCount => count.accuracy !== null)
    .filter(
      (count) =>
        count.id !== current.id &&
        count.status === 'completed' &&
        count.reversed_at === null &&
        countCompleteness(count) === countCompleteness(current) &&
        at(count) < at(current),
    )
    .sort((a, b) => at(a) - at(b))
    .slice(-PREVIOUS_COUNTS)
}

/** "3,5 pontos acima da anterior", "1 ponto abaixo da anterior" or "igual à anterior". */
export function accuracyChange(current: string, previous: string): string {
  const change = addDecimal(current, previous.startsWith('-') ? previous.slice(1) : `-${previous}`, 1)
  if (isZero(change)) return 'igual à anterior'
  const points = formatDecimal(magnitude(change))
  return `${points} ${points === '1' ? 'ponto' : 'pontos'} ${change.startsWith('-') ? 'abaixo' : 'acima'} da anterior`
}
