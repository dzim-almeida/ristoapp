import { describe, expect, it } from 'vitest'

import { bandPath, flow } from './flow'

const sum = (values: (number | undefined)[]) => values.reduce<number>((total, value) => total + (value ?? 0), 0)

describe('flow', () => {
  it('measures the main frame', () => {
    // case 01
    const { height, rows, bands } = flow([29600, 9300, 1500, 2700])

    expect(height).toBeCloseTo(361.4, 1)
    expect(rows[0]).toBeCloseTo(177.3, 1)
    expect(rows[1]).toBeCloseTo(68.1, 1)
    expect(rows.slice(2)).toEqual([58, 58])
    expect(bands[0]!.thickness).toBeCloseTo(159.3, 1)
    expect(bands[0]!.left).toBeCloseTo(64.7, 1)
    expect(bands[0]!.right).toBeCloseTo(9, 1)
    expect(bands[1]!.thickness).toBeCloseTo(50.1, 1)
    expect(bands[1]!.left).toBeCloseTo(224, 1)
    expect(bands[1]!.right).toBeCloseTo(186.3, 1)
    expect(bands[3]!.right).toBeCloseTo(325.1, 1)
  })

  it('draws a fifth band for the adjustments, and none for a negative value', () => {
    // case 02
    expect(flow([148900, 41500, 7600, 4200, 14300]).bands.every(Boolean)).toBe(true)

    const { rows, bands } = flow([29600, 9300, 1500, -400])
    expect(bands[3]).toBeNull()
    expect(rows[3]).toBe(58)
    expect(sum(bands.map((band) => band?.thickness))).toBeCloseTo(232, 6)
  })

  it('keeps a small value visible', () => {
    expect(flow([100000, 1]).bands[1]!.thickness).toBe(2)
  })

  it('draws nothing when everything is zero', () => {
    // case 03
    expect(flow([0, 0, 0])).toEqual({ height: 174, rows: [58, 58, 58], bands: [null, null, null] })
  })

  it('writes a band as a straight, a curve and a straight, there and back', () => {
    expect(bandPath({ left: 10, right: 0, thickness: 4 })).toBe('M0 10H16C115 10 115 0 220 0H230V4H220C115 4 115 14 16 14H0Z')
  })
})
