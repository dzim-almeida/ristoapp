// The slices of a ring, clockwise from the top (Dashboard 13 §5.1). Geometry only: the money stays in decimal text.

export interface Slice {
  key: string
  /** Degrees from the top. */
  start: number
  end: number
  /** For a path with fill-rule="evenodd". */
  path: string
}

const TURN = 360
/** A small purchase does not disappear. */
const SMALLEST = 3
const MARGIN = 1

/** The degrees of each part: the ones under the smallest get it, and the others share the rest. */
function anglesOf(sizes: number[]): number[] {
  const small = new Set<number>()
  for (;;) {
    const rest = TURN - small.size * SMALLEST
    const total = sizes.reduce((sum, size, index) => (small.has(index) ? sum : sum + size), 0)
    const angles = sizes.map((size, index) => (small.has(index) ? SMALLEST : (size / total) * rest))
    const under = angles.flatMap((angle, index) => (!small.has(index) && angle < SMALLEST ? [index] : []))
    if (!under.length) return angles
    under.forEach((index) => small.add(index))
  }
}

export function ringSlices(parts: { key: string; amount: string }[], { size, thickness }: { size: number; thickness: number }): Slice[] {
  const sized = parts.map(({ key, amount }) => ({ key, size: Number(amount) })).filter((part) => part.size > 0)
  const center = size / 2
  const outer = center - MARGIN
  const inner = outer - thickness
  const point = (radius: number, angle: number): string => {
    const radians = (angle * Math.PI) / 180
    return `${Number((center + radius * Math.sin(radians)).toFixed(3))} ${Number((center - radius * Math.cos(radians)).toFixed(3))}`
  }
  const circle = (radius: number): string =>
    `M${point(radius, 0)}A${radius} ${radius} 0 1 1 ${point(radius, 180)}A${radius} ${radius} 0 1 1 ${point(radius, 0)}Z`

  if (sized.length === 1) return [{ key: sized[0]!.key, start: 0, end: TURN, path: circle(outer) + circle(inner) }]

  let start = 0
  return anglesOf(sized.map((part) => part.size)).map((angle, index) => {
    const from = start
    const end = (start += angle)
    const long = angle > TURN / 2 ? 1 : 0
    const path =
      `M${point(outer, from)}A${outer} ${outer} 0 ${long} 1 ${point(outer, end)}` +
      `L${point(inner, end)}A${inner} ${inner} 0 ${long} 0 ${point(inner, from)}Z`
    return { key: sized[index]!.key, start: from, end, path }
  })
}
