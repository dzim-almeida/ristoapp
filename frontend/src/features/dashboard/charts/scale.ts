// The round steps of the axes (Dashboard 12 §4.1)

const MOST_DIVISIONS = 6
/** Sums of steps like 0.2 leave a tail in floating point. */
const clean = (value: number): number => Number(value.toFixed(6))

/** 0.1, 0.2, 0.5, 1, 2, 5, 10... */
export function* roundSteps(): Generator<number, never> {
  for (let power = 0.1; ; power *= 10) {
    for (const digit of [1, 2, 5]) yield clean(digit * power)
  }
}

/** The smallest step that takes `max` in up to six divisions, and the top of the axis. */
export function niceStep(max: number): { step: number; top: number } {
  for (const step of roundSteps()) {
    const divisions = Math.max(1, Math.ceil(clean(max / step)))
    if (divisions <= MOST_DIVISIONS) return { step, top: clean(step * divisions) }
  }
  throw new Error('unreachable')
}

/** Every mark from zero to the top. */
export function ticks({ step, top }: { step: number; top: number }): number[] {
  return Array.from({ length: Math.round(top / step) + 1 }, (_, index) => clean(index * step))
}
