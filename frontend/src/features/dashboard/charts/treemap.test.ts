import { describe, expect, it } from 'vitest'

import { treemap } from './treemap'

const sizes = (values: number[]) => treemap(values, 590, 268, 4).map((block) => block && [block.width, block.height])

describe('treemap', () => {
  it('returns the blocks of the main frame', () => {
    // case 01
    const expected = [[210.4, 268], [222, 152.9], [222, 111.1], [149.6, 103.8], [149.6, 103.8], [149.6, 52.5]] // prettier-ignore

    const blocks = sizes([7400, 4500, 3300, 2100, 2100, 1100])

    blocks.forEach((block, index) => {
      expect(Math.abs(block![0]! - expected[index]![0]!)).toBeLessThan(0.1)
      expect(Math.abs(block![1]! - expected[index]![1]!)).toBeLessThan(0.1)
    })
  })

  it('fills the map with one group and puts two side by side', () => {
    // case 02
    expect(treemap([7400], 590, 268, 4)).toEqual([{ x: 0, y: 0, width: 590, height: 268 }])

    const [first, second] = treemap([7400, 4500], 590, 268, 4)
    expect(first!.width).toBeCloseTo(365.4, 1)
    expect(second!.width).toBeCloseTo(220.6, 1)
    expect(second!.x).toBeCloseTo(369.4, 1)
    expect(first!.height).toBeCloseTo(268, 6)
    expect(second!.height).toBeCloseTo(268, 6)
  })

  it('leaves out zero and negative values, and accepts an empty list', () => {
    // case 03
    expect(treemap([], 590, 268, 4)).toEqual([])
    expect(treemap([0, -40], 590, 268, 4)).toEqual([null, null])
    expect(treemap([0, 100, -40], 590, 268, 4)).toEqual([null, { x: 0, y: 0, width: 590, height: 268 }, null])
  })

  it('keeps the areas in proportion to the values, in any order of them', () => {
    const values = [2100, 7400, 1100, 4500, 3300, 2100]
    const blocks = treemap(values, 600, 300, 0)

    blocks.forEach((block, index) => {
      expect((block!.width * block!.height) / (600 * 300)).toBeCloseTo(values[index]! / 20500, 6)
    })
  })
})
