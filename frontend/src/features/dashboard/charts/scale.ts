// The round steps of the axes that start at zero (Dashboard 12 §4.1)

const MOST_DIVISIONS = 6
/** Sums of steps like 0.2 leave a tail in floating point. */
const clean = (value: number): number => Number(value.toFixed(6))

/** The smallest step of 1, 2, 5 (from 0.1 on) that takes `max` in up to six divisions, and the top of the axis. */
export function niceStep(max: number): { step: number; top: number } {
  for (let power = 0.1; ; power *= 10) {
    for (const digit of [1, 2, 5]) {
      const step = clean(digit * power)
      const divisions = Math.max(1, Math.ceil(clean(max / step)))
      if (divisions <= MOST_DIVISIONS) return { step, top: clean(step * divisions) }
    }
  }
}

/** Every mark from zero to the top. */
export function ticks({ step, top }: { step: number; top: number }): number[] {
  return Array.from({ length: Math.round(top / step) + 1 }, (_, index) => clean(index * step))
}
