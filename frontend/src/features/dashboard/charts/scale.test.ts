import { describe, expect, it } from 'vitest'

import { niceStep, ticks } from './scale'

describe('niceStep', () => {
  it.each([
    [44, 10, 50],
    [112, 20, 120],
    [0.8, 0.2, 0.8],
    [0, 0.1, 0.1],
    [60, 10, 60],
    [61, 20, 80],
    [1250, 500, 1500],
  ])('takes %d in steps of %d up to %d', (max, step, top) => {
    // case 01
    expect(niceStep(max)).toEqual({ step, top })
  })

  it('lists the marks from zero to the top', () => {
    expect(ticks(niceStep(44))).toEqual([0, 10, 20, 30, 40, 50])
    expect(ticks(niceStep(0.8))).toEqual([0, 0.2, 0.4, 0.6, 0.8])
  })
})
