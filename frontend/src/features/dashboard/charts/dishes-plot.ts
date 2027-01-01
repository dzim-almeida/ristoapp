// Where each dish goes in the chart: the CMV % to the right, the cost upwards (Dashboard 12 §4.1).
// Geometry only: the money and the percents that are written stay in decimal text.
import type { DishRow } from '../types'
import { niceStep, ticks } from './scale'

export interface PlotSize {
  width: number
  height: number
  phone: boolean
}

export interface Bubble {
  key: string
  dish: DishRow
  x: number
  y: number
  r: number
}

const FIRST_PERCENT = 10
const LAST_PERCENT = 50
const MARKS = [10, 20, 28, 35, 40, 50]
/** The bands are of the API; here they only divide the drawing. */
const BANDS = [
  { health: 'profitable', from: 10, to: 28 },
  { health: 'balanced', from: 28, to: 35 },
  { health: 'alert', from: 35, to: null },
] as const

const TOP = 30
const BELOW_ZERO = 18
const OVER_WIDTH = 64
const BAND_GAP = 1
/** Two marks closer than this would touch: 40% goes away beside 35%. */
const MARK_WIDTH = 36
const MANY = 50
const SIZES = { regular: { min: 6.5, max: 21 }, small: { min: 5, max: 15 } }

const NEAR = 8
const REACH = 12

export function plotDishes(dishes: DishRow[], { width, height, phone }: PlotSize) {
  const left = phone ? 38 : 46
  const right = width - (phone ? 4 : 8)
  const base = height - 2
  const zero = base - BELOW_ZERO

  const placed = dishes.flatMap((dish) =>
    dish.cost === null || dish.cmv_percent === null ? [] : [{ dish, cost: Number(dish.cost), percent: Number(dish.cmv_percent), sold: Number(dish.sold ?? 0) }],
  )
  const over = placed.some(({ percent }) => percent > LAST_PERCENT)
  const end = over ? right - OVER_WIDTH : right

  const x = (percent: number): number => left + ((Math.max(percent, FIRST_PERCENT) - FIRST_PERCENT) / (LAST_PERCENT - FIRST_PERCENT)) * (end - left)
  const scale = niceStep(Math.max(0, ...placed.map(({ cost }) => cost)))
  const y = (cost: number): number => zero - (cost / scale.top) * (zero - TOP)

  const { min, max } = phone || placed.length > MANY ? SIZES.small : SIZES.regular
  const most = Math.max(0, ...placed.map(({ sold }) => sold))
  /** The area follows what was sold, not the radius (D2). */
  const radius = (sold: number): number => (most > 0 ? Math.sqrt(min ** 2 + (max ** 2 - min ** 2) * (sold / most)) : min)

  const bubbles: Bubble[] = placed
    .map(({ dish, cost, percent, sold }) => {
      const r = radius(sold)
      return {
        key: `${dish.kind}-${dish.id}`,
        dish,
        // Whole inside the axes: at their corner it would cover the marks
        x: percent > LAST_PERCENT ? right - OVER_WIDTH / 2 : Math.min(Math.max(x(percent), left + r), right - r),
        y: Math.min(y(cost), base - r),
        r,
      }
    })
    .sort((a, b) => b.r - a.r)

  return {
    left,
    right,
    base,
    top: TOP,
    bubbles,
    /** Where "+ de 50%" starts and its center, when some dish is there. */
    over: over ? { x: end, center: right - OVER_WIDTH / 2 } : null,
    bands: BANDS.map(({ health, from, to }) => {
      const start = x(from) + (from === FIRST_PERCENT ? 0 : BAND_GAP)
      return { health, x: x(from), end: to === null ? right : x(to), label: { x: start, width: (to === null ? right : x(to) - BAND_GAP) - start } }
    }),
    percents: MARKS.filter((mark) => (mark === 40 ? x(40) - x(35) >= MARK_WIDTH : mark !== LAST_PERCENT || !over)).map((value) => ({ value, x: x(value) })),
    costs: ticks(scale).map((value) => ({ value, y: y(value), cents: scale.step < 1 })),
  }
}

const distance = (a: { x: number; y: number }, b: { x: number; y: number }): number => Math.hypot(a.x - b.x, a.y - b.y)

/** The bubble closest to the pointer, up to 12 px from its border. */
export function nearestBubble(bubbles: Bubble[], point: { x: number; y: number }): Bubble | null {
  const reached = bubbles.filter((bubble) => distance(bubble, point) - bubble.r <= REACH)
  return reached.sort((a, b) => distance(a, point) - distance(b, point))[0] ?? null
}

const byPercent = (a: Bubble, b: Bubble): number =>
  Number(a.dish.cmv_percent) - Number(b.dish.cmv_percent) || Number(a.dish.cost) - Number(b.dish.cost) || a.dish.name.localeCompare(b.dish.name)

/** In the order of the CMV %: the one of the arrow keys. */
export const walkOrder = (bubbles: Bubble[]): Bubble[] => [...bubbles].sort(byPercent)

/** The ones at the same point as this one, itself included. */
export const samePoint = (bubbles: Bubble[], chosen: Bubble): Bubble[] => walkOrder(bubbles.filter((bubble) => distance(bubble, chosen) <= NEAR))
