// The two counts of "Personalizado" (Dashboard 08 §6). The counts come newest first.
import type { CountOption } from '../types'

export interface CountRange {
  first: string | null
  last: string | null
}

export const NO_RANGE: CountRange = { first: null, last: null }

/** The first click marks the first count and the second the last one, swapped when it is older; the next starts again. */
export function pickCount(range: CountRange, id: string, counts: CountOption[]): CountRange {
  if (range.first === null || range.last !== null) return { first: id, last: null }
  if (range.first === id) return range
  const position = (count: string) => counts.findIndex((each) => each.id === count)
  return position(id) < position(range.first) ? { first: range.first, last: id } : { first: id, last: range.first }
}

/** The counts of the range, both ends included, newest first. */
export function countsBetween({ first, last }: CountRange, counts: CountOption[]): CountOption[] {
  if (first === null || last === null) return []
  return counts.slice(counts.findIndex(({ id }) => id === last), counts.findIndex(({ id }) => id === first) + 1)
}

/** Each count but the first may close a cycle; an incomplete one breaks the cycles around it. */
export function cyclesBetween(range: CountRange, counts: CountOption[]): number {
  return countsBetween(range, counts).slice(0, -1).filter((count) => count.closes_cycle).length
}
