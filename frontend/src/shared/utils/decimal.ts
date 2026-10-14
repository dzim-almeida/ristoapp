// Decimals as the API sends them: fixed-point text ("1234.500"), never Number (UI-05 §6.5).
// Quantities in the base unit reach 19 digits, beyond the precision of a float, so the
// formatting works on the digits and the only arithmetic uses BigInt (decision 24).

const FIXED_POINT = /^(-?)(\d+)(?:\.(\d+))?$/

interface ParsedDecimal {
  negative: boolean
  /** All digits, integer and fraction, without the point. */
  digits: bigint
  /** Number of fraction digits. */
  scale: number
}

function parse(value: string): ParsedDecimal {
  const match = FIXED_POINT.exec(value)
  if (!match) throw new Error(`Invalid decimal text: ${value}`)
  const [, sign, integer, fraction = ''] = match
  return { negative: sign === '-', digits: BigInt(integer + fraction), scale: fraction.length }
}

const TEN = BigInt(10)
const pow10 = (exponent: number): bigint => TEN ** BigInt(exponent)

/** Magnitude rescaled to `places`, rounding half up (away from zero) when it drops digits. */
function rescale(digits: bigint, from: number, places: number): bigint {
  if (places >= from) return digits * pow10(places - from)
  const divisor = pow10(from - places)
  const quotient = digits / divisor
  return (digits % divisor) * BigInt(2) >= divisor ? quotient + BigInt(1) : quotient
}

/** Text of a magnitude with `places` fraction digits: (12000n, 3) -> ["12", "000"]. */
function split(digits: bigint, places: number): [string, string] {
  const text = digits.toString().padStart(places + 1, '0')
  return [text.slice(0, text.length - places), text.slice(text.length - places)]
}

function groupThousands(integer: string): string {
  return integer.replace(/\B(?=(\d{3})+(?!\d))/g, '.')
}

/** "1234.5" -> "1.234,5"; minPlaces pads, maxPlaces rounds half up; null -> "—". */
export function formatDecimal(
  value: string | null,
  options?: { minPlaces?: number; maxPlaces?: number },
): string {
  if (value === null) return '—'
  const { negative, digits, scale } = parse(value)
  const minPlaces = options?.minPlaces ?? 0
  const places = options?.maxPlaces !== undefined ? Math.min(scale, options.maxPlaces) : scale
  const magnitude = rescale(digits, scale, places)
  const [integer, rawFraction] = split(magnitude, places)
  // Trailing zeros go, but never below minPlaces (revision 1)
  const fraction = rawFraction.replace(/0+$/, '').padEnd(minPlaces, '0')
  const sign = negative && magnitude !== BigInt(0) ? '-' : ''
  return `${sign}${groupThousands(integer)}${fraction ? `,${fraction}` : ''}`
}

/** "72480.5" -> "R$ 72.480,50" (always 2 places, plain space); null -> "—". */
export function formatMoney(value: string | null): string {
  if (value === null) return '—'
  return `R$ ${formatDecimal(value, { minPlaces: 2, maxPlaces: 2 })}`
}

/** Exact a × b, rounded half up to `places`: ("10", "1200.0000", 4) -> "12000.0000". */
export function multiplyDecimal(a: string, b: string, places: number): string {
  const left = parse(a)
  const right = parse(b)
  const magnitude = rescale(left.digits * right.digits, left.scale + right.scale, places)
  const [integer, fraction] = split(magnitude, places)
  const sign = left.negative !== right.negative && magnitude !== BigInt(0) ? '-' : ''
  return `${sign}${integer}${places > 0 ? `.${fraction}` : ''}`
}

/**
 * Exact a + b, rounded half up to `places` (Transactions 06 §7.3): ("45.5", "15", 3) ->
 * "60.500". Subtracting is adding the negative.
 */
export function addDecimal(a: string, b: string, places: number): string {
  const left = parse(a)
  const right = parse(b)
  const scale = Math.max(left.scale, right.scale)
  const signed = (value: ParsedDecimal) => (value.negative ? -BigInt(1) : BigInt(1)) * rescale(value.digits, value.scale, scale)
  const sum = signed(left) + signed(right)
  const negative = sum < BigInt(0)
  const magnitude = rescale(negative ? -sum : sum, scale, places)
  const [integer, fraction] = split(magnitude, places)
  const sign = negative && magnitude !== BigInt(0) ? '-' : ''
  return `${sign}${integer}${places > 0 ? `.${fraction}` : ''}`
}

/** Exact comparison of two fixed-point texts (revision 2). */
export function compareDecimal(a: string, b: string): -1 | 0 | 1 {
  const left = parse(a)
  const right = parse(b)
  const scale = Math.max(left.scale, right.scale)
  const signed = (value: ParsedDecimal) => (value.negative ? -BigInt(1) : BigInt(1)) * rescale(value.digits, value.scale, scale)
  const difference = signed(left) - signed(right)
  if (difference === BigInt(0)) return 0
  return difference > BigInt(0) ? 1 : -1
}
