import { describe, expect, it } from 'vitest'

import { NOVEMBER_PERIODS } from '../test-support/fixtures'
import { cyclesBetween, NO_RANGE, pickCount } from './custom-period'

const COUNTS = NOVEMBER_PERIODS.counts // newest first
const [CT4, CT3, CT2, CT1] = COUNTS.map((count) => count.id) as [string, string, string, string]

describe('the range of the custom period', () => {
  it('marks the first and then the last, in any order, and starts again after both', () => {
    // Dashboard 08 · case 01
    const first = pickCount(NO_RANGE, CT2, COUNTS)
    expect(first).toEqual({ first: CT2, last: null })
    expect(pickCount(first, CT4, COUNTS)).toEqual({ first: CT2, last: CT4 })
    expect(pickCount(first, CT1, COUNTS)).toEqual({ first: CT1, last: CT2 })
    expect(pickCount(first, CT2, COUNTS)).toEqual(first)
    expect(pickCount({ first: CT2, last: CT4 }, CT3, COUNTS)).toEqual({ first: CT3, last: null })
  })

  it('counts the cycles that the counts after the first one close', () => {
    // case 02
    expect(cyclesBetween({ first: CT1, last: CT4 }, COUNTS)).toBe(3)
    expect(cyclesBetween({ first: CT3, last: CT4 }, COUNTS)).toBe(1)
    expect(cyclesBetween({ first: CT3, last: null }, COUNTS)).toBe(0)

    // CT3 is incomplete: neither its cycle nor the next one is complete
    const broken = COUNTS.map((count, index) => ({ ...count, complete: index !== 1, closes_cycle: index === 2 }))
    expect(cyclesBetween({ first: CT1, last: CT4 }, broken)).toBe(1)
    expect(cyclesBetween({ first: CT2, last: CT4 }, broken)).toBe(0)
  })
})
