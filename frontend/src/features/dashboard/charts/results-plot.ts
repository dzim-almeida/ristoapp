// The chart of the cycles: two lines in percent, or bars in R$ (Dashboard 14 §4 and §5).
// Geometry only: the values that are written stay in decimal text.
import { roundSteps } from './scale'

export interface ChartSize {
  width: number
  phone: boolean
}
export interface LinePoint {
  cmv: number | null
  forecast: number | null
  previous: boolean
}
export interface BarPoint {
  cmv: number | null
  previous: boolean
}

interface Axis {
  from: number
  to: number
  step: number
}
export interface PlottedValue {
  y: number
  /** Baseline of its label. */
  labelY: number
}

const TOP = 34
/** The bottom of the axis, of the shade of a period and of the whole drawing. */
const HEIGHTS = { regular: { base: 234, shade: 278, height: 280 }, phone: { base: 204, shade: 232, height: 244 } }
/** Room for the names of the axis. */
const LEFT = { percent: { regular: 40, phone: 34 }, money: { regular: 44, phone: 42 } }

const PERCENT_DIVISIONS = 6
const MONEY_DIVISIONS = 4
const LOWEST_SHARE = 0.09
/** The value over the tallest bar stays inside the axis. */
const HEADROOM = 1.03

const LABEL = { over: -12.4, under: 21.4, bar: -7.4 }
/** Half of the widest label, and how much a line may climb beside its point before it touches the text. */
const LABEL_HALF = { regular: 21, phone: 18 }
const LABEL_CLEARANCE = 7
const BAR = { most: 72, share: 0.5 }

/** `fits`: whether what is drawn has room in that axis. */
function axis(low: number, high: number, smallest: number, most: number, fits: (axis: Axis) => boolean = () => true): Axis {
  for (const step of roundSteps()) {
    if (step < smallest) continue
    const from = Math.floor(low / step) * step
    const to = Math.ceil(high / step) * step
    if ((to - from) / step <= most && fits({ from, to, step })) return { from, to, step }
  }
  throw new Error('unreachable')
}

/** One point of room on each side, never under 0%; with a larger step, enough for the label under the lowest point. */
export function percentAxis(values: number[]): Axis {
  const lowest = Math.max(0, Math.min(...values))
  const fits = ({ from, to }: Axis): boolean => from === 0 || (lowest - from) / (to - from) >= LOWEST_SHARE
  return axis(Math.max(0, lowest - 1), Math.max(1, ...values) + 1, 2, PERCENT_DIVISIONS, fits)
}

/** From zero, or from the lowest negative CMV. */
export const moneyAxis = (values: number[]): Axis => axis(Math.min(0, ...values), Math.max(100, ...values) * HEADROOM, 1, MONEY_DIVISIONS)

/** What both charts have in common: equal columns, with the point in the middle of each one. */
function layout(count: number, unit: keyof typeof LEFT, { width, phone }: ChartSize, { from, to, step }: Axis) {
  const size = phone ? 'phone' : 'regular'
  const { base, shade, height } = HEIGHTS[size]
  const left = LEFT[unit][size]
  const column = (width - left) / count
  const y = (value: number): number => base - ((Math.min(Math.max(value, from), to) - from) / (to - from)) * (base - TOP)
  return {
    y,
    plot: {
      left,
      right: width,
      base,
      shade,
      height,
      column,
      centers: Array.from({ length: count }, (_, index) => left + column * (index + 0.5)),
      marks: Array.from({ length: Math.round((to - from) / step) + 1 }, (_, index) => ({ value: from + index * step, y: y(from + index * step) })),
    },
  }
}
export type Plot = ReturnType<typeof layout>['plot']

const point = (x: number, y: number): string => `${Number(x.toFixed(2))} ${Number(y.toFixed(2))}`

export function plotLines(points: LinePoint[], size: ChartSize) {
  const values = points.flatMap(({ cmv, forecast }) => [cmv, forecast]).filter((value) => value !== null)
  const { y, plot } = layout(points.length, 'percent', size, percentAxis(values.length ? values : [0]))

  const dots = points.flatMap(({ cmv, forecast, previous }, index) => {
    if (cmv === null) return []
    // The larger value goes over its point, and the smaller one under it
    const above = forecast === null || cmv >= forecast
    const place = (value: number, over: boolean) => ({ y: y(value), over })
    return [
      {
        index,
        x: plot.centers[index]!,
        previous,
        gap: forecast === null ? 0 : cmv - forecast,
        cmv: place(cmv, above),
        forecast: forecast === null ? null : place(forecast, !above),
      },
    ]
  })

  const segments: { key: string; line: 'cmv' | 'forecast'; x1: number; y1: number; x2: number; y2: number; dashed: boolean }[] = []
  // One path for the whole area: two neighbours painted apart would show a seam
  let area = ''
  dots.forEach((a, position) => {
    const b = dots[position + 1]
    if (!b || b.index !== a.index + 1) return
    const link = { x1: a.x, x2: b.x, dashed: a.previous }
    segments.push({ ...link, key: `cmv-${a.index}`, line: 'cmv', y1: a.cmv.y, y2: b.cmv.y })
    if (!a.forecast || !b.forecast) return
    segments.push({ ...link, key: `forecast-${a.index}`, line: 'forecast', y1: a.forecast.y, y2: b.forecast.y })

    if (a.gap <= 0 && b.gap <= 0) return
    // Where the lines cross, for the area never to go under the forecast (D2)
    const share = a.gap / (a.gap - b.gap)
    const crossing = a.gap * b.gap < 0 ? point(a.x + (b.x - a.x) * share, a.cmv.y + (b.cmv.y - a.cmv.y) * share) : null
    const start = [point(a.x, a.cmv.y), point(a.x, a.forecast.y)]
    const end = [point(b.x, b.cmv.y), point(b.x, b.forecast.y)]
    const corners = !crossing ? [start[0], end[0], end[1], start[1]] : a.gap > 0 ? [start[0], crossing, start[1]] : [crossing, end[0], end[1]]
    area += `M${corners.join('L')}Z`
  })

  // One or two cycles, or one between two without a CMV %, leave little or no area: a line links both values (frame 2)
  const drawn = new Set(dots.map(({ index }) => index))
  const stems = dots.flatMap(({ index, x, gap, cmv, forecast }) => {
    const alone = !drawn.has(index - 1) && !drawn.has(index + 1)
    return forecast && gap > 0 && (alone || points.length <= 2) ? [{ x, y1: cmv.y, y2: forecast.y }] : []
  })

  // Narrow columns make steep lines, which would cross the text: the label goes as far as the line does under it
  const half = Math.min(1, LABEL_HALF[size.phone ? 'phone' : 'regular'] / plot.column)
  const labelled = dots.map((dot) => {
    const beside = segments.flatMap(({ x1, y1, x2, y2 }) => (x1 === dot.x ? y1 + (y2 - y1) * half : x2 === dot.x ? y2 + (y1 - y2) * half : []))
    const label = ({ y: at, over }: { y: number; over: boolean }): PlottedValue => {
      const reach = Math.max(0, ...beside.map((line) => (over ? at - line : line - at)))
      const away = Math.max(0, reach - LABEL_CLEARANCE)
      return { y: at, labelY: at + (over ? LABEL.over - away : LABEL.under + away) }
    }
    return { ...dot, cmv: label(dot.cmv), forecast: dot.forecast && label(dot.forecast) }
  })

  return { ...plot, dots: labelled, segments, area, stems }
}

export function plotBars(points: BarPoint[], size: ChartSize) {
  const { y, plot } = layout(points.length, 'money', size, moneyAxis(points.flatMap(({ cmv }) => cmv ?? [])))
  const zero = y(0)
  const width = Math.min(BAR.most, plot.column * BAR.share)

  const bars = points.flatMap(({ cmv, previous }, index) => {
    if (cmv === null) return []
    const down = cmv < 0
    const top = down ? zero : y(cmv)
    // A negative CMV is written over the zero, away from the dates
    return [{ index, x: plot.centers[index]! - width / 2, y: top, width, height: Math.abs(y(cmv) - zero), previous, down, labelY: top + LABEL.bar }]
  })
  return { ...plot, zero, bars }
}
