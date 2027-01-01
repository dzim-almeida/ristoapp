// The flow of the CMV: one stack at the left opens into a band per line at the right (Dashboard 10 §4.2).

export const FLOW_WIDTH = 230

const STACK = 232
const MIN_BAND = 2
const MIN_ROW = 58
const ROW_GAP = 18

// A straight of 16 px, a curve of 204 px and a straight of 10 px
const CURVE_START = 16
const CURVE_END = 220
const BEND = 115

export interface Band {
  /** Its top at the left, in the stack. */
  left: number
  /** Its top at the right, in its line. */
  right: number
  thickness: number
}

/** The height of each line, and its band: null for a value that is not positive. */
export function flow(values: readonly number[]): { height: number; rows: number[]; bands: (Band | null)[] } {
  const total = values.reduce((sum, value) => sum + Math.max(value, 0), 0)
  const thickness = values.map((value) => (value > 0 ? Math.max((value / total) * STACK, MIN_BAND) : 0))
  const rows = thickness.map((band) => Math.max(MIN_ROW, band + ROW_GAP))
  const height = rows.reduce((sum, row) => sum + row, 0)

  let left = (height - thickness.reduce((sum, band) => sum + band, 0)) / 2
  let row = 0
  const bands = thickness.map((band, index) => {
    const placed = band > 0 ? { left, right: row + (rows[index]! - band) / 2, thickness: band } : null
    left += band
    row += rows[index]!
    return placed
  })
  return { height, rows, bands }
}

/** The outline of a band: over the top to the right, and back under it. */
export function bandPath({ left, right, thickness }: Band): string {
  const y = (value: number): number => Math.round(value * 100) / 100
  const [from, to, under, back] = [y(left), y(right), y(right + thickness), y(left + thickness)]
  return (
    `M0 ${from}H${CURVE_START}C${BEND} ${from} ${BEND} ${to} ${CURVE_END} ${to}H${FLOW_WIDTH}` +
    `V${under}H${CURVE_END}C${BEND} ${under} ${BEND} ${back} ${CURVE_START} ${back}H0Z`
  )
}
