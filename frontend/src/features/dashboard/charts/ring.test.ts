import { describe, expect, it } from 'vitest'

import { ringSlices } from './ring'

const SIZE = { size: 156, thickness: 26 }
const parts = (...amounts: string[]) => amounts.map((amount, index) => ({ key: String(index), amount }))
const angles = (...amounts: string[]) => ringSlices(parts(...amounts), SIZE).map(({ start, end }) => end - start)

describe('ringSlices', () => {
  // case 05
  it('goes around in the order of the parts, from the top', () => {
    const slices = ringSlices(parts('17200.00', '7600.00', '6800.00', '5100.00', '2600.00', '2200.00', '1900.00'), SIZE)

    expect(slices.map(({ key }) => key)).toEqual(['0', '1', '2', '3', '4', '5', '6'])
    expect(slices[0]!.start).toBe(0)
    slices.slice(1).forEach((slice, index) => expect(slice.start).toBe(slices[index]!.end))
    expect(slices.at(-1)!.end).toBeCloseTo(360)
    expect(slices[0]!.end).toBeCloseTo((17200 / 43400) * 360)
    // Outer radius of 77: one pixel inside the box, as in the frame
    expect(slices[0]!.path).toMatch(/^M78 1A77 77 0 0 1 /)
  })

  it('draws a slice over half of the ring by its long arc', () => {
    expect(ringSlices(parts('90.00', '10.00'), SIZE)[0]!.path).toMatch(/^M78 1A77 77 0 1 1 /)
  })

  it('gives three degrees to what would disappear', () => {
    const [large, small] = angles('99.90', '0.10')

    expect(small).toBeCloseTo(3)
    expect(large).toBeCloseTo(357)
  })

  it('keeps every slice at three degrees or more', () => {
    const slices = angles('100000.00', '850.00', '1.00', '1.00')

    expect(Math.min(...slices)).toBeGreaterThanOrEqual(3 - 1e-9)
    expect(slices.reduce((sum, angle) => sum + angle, 0)).toBeCloseTo(360)
  })

  it('draws one part as the whole circle, and nothing without a positive part', () => {
    const [only, ...rest] = ringSlices(parts('0.00', '10.00'), SIZE)

    expect(rest).toEqual([])
    expect(only).toMatchObject({ key: '1', start: 0, end: 360 })
    expect(only!.path.match(/A/g)).toHaveLength(4)
    expect(ringSlices(parts('0.00'), SIZE)).toEqual([])
  })
})
