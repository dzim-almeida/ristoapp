// Gross, net and correction factor of a composition line: two of three (decision 12, Tech-spec
// 07 §8.1). Pure functions over fixed-point text, never Number. The backend recalculates and is
// the source (Tech-spec 03 §4.4): the screen only shows the third value while the user types.
import { compareDecimal } from '@/shared/utils/decimal'

import type { CompositionLineValues, Unit } from './types'

const FIXED_POINT = /^(\d+)(?:\.(\d+))?$/
const TEN = BigInt(10)

function parse(value: string): { digits: bigint; scale: number } {
  const match = FIXED_POINT.exec(value)
  if (!match) throw new Error(`Invalid decimal text: ${value}`)
  const [, integer, fraction = ''] = match
  return { digits: BigInt(integer + fraction), scale: fraction.length }
}

/** Exact a ÷ b of positive decimals, rounded half up to `places`; null when b is zero. */
export function divideDecimal(a: string, b: string, places: number): string | null {
  const left = parse(a)
  const right = parse(b)
  if (right.digits === BigInt(0)) return null
  // a / b = (aDigits / 10^aScale) / (bDigits / 10^bScale); one place more to round
  const numerator = left.digits * TEN ** BigInt(places + 1 + right.scale)
  const denominator = right.digits * TEN ** BigInt(left.scale)
  const raw = numerator / denominator
  const rounded = (raw + BigInt(5)) / TEN
  const text = rounded.toString().padStart(places + 1, '0')
  return places === 0 ? text : `${text.slice(0, -places)}.${text.slice(-places)}`
}

const isPositive = (value: string | null): value is string => value !== null && compareDecimal(value, '0') > 0

/** The gross changed: the value typed last (net or factor) stays and the other follows. */
export function onGross(line: CompositionLineValues, gross: string | null): CompositionLineValues {
  const next = { ...line, gross }
  if (!isPositive(gross)) return next
  if (line.lastEdited === 'factor' && isPositive(line.factor)) return { ...next, net: divideDecimal(gross, line.factor, 3) }
  if (line.lastEdited === 'net' && isPositive(line.net)) return { ...next, factor: divideDecimal(gross, line.net, 2) }
  return next
}

/** The net was typed: the factor follows (gross ÷ net). */
export function onNet(line: CompositionLineValues, net: string | null): CompositionLineValues {
  const next: CompositionLineValues = { ...line, net, lastEdited: 'net' }
  return isPositive(line.gross) && isPositive(net) ? { ...next, factor: divideDecimal(line.gross, net, 2) } : next
}

/** The factor was typed: the net follows (gross ÷ factor). */
export function onFactor(line: CompositionLineValues, factor: string | null): CompositionLineValues {
  const next: CompositionLineValues = { ...line, factor, lastEdited: 'factor' }
  return isPositive(line.gross) && isPositive(factor) ? { ...next, net: divideDecimal(line.gross, factor, 3) } : next
}

const UNITS_OF_KIND: Record<Unit, Unit[]> = {
  kg: ['kg', 'g'],
  g: ['kg', 'g'],
  l: ['l', 'ml'],
  ml: ['l', 'ml'],
  un: ['un'],
}

/** Units a line may use: the ones of the same quantity as its item (decision 11). */
export function allowedUnits(itemUnit: Unit): Unit[] {
  return UNITS_OF_KIND[itemUnit]
}
