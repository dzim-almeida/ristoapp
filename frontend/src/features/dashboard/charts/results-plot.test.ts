import { describe, expect, it } from 'vitest'

import { type LinePoint, moneyAxis, percentAxis, plotBars, plotLines } from './results-plot'

const DESKTOP = { width: 918, phone: false }
const PHONE = { width: 316, phone: true }
const point = (cmv: number | null, forecast: number | null, previous = false): LinePoint => ({ cmv, forecast, previous })
/** Frame 1. */
const FRAME_1 = [point(30.5, 28.1, true), point(31.1, 28.4, true), point(31.7, 29.1), point(32.2, 28.8)]

describe('percentAxis', () => {
  // case 01
  it.each([
    ['frame 1', [28.1, 32.2], { from: 26, to: 34, step: 2 }],
    ['frame 4', [26.8, 32.3], { from: 24, to: 34, step: 2 }],
    ['a wide range', [3, 48], { from: 0, to: 50, step: 10 }],
    ['one cycle far over the others', [28, 120], { from: 0, to: 150, step: 50 }],
    ['almost zero', [0.5, 4], { from: 0, to: 6, step: 2 }],
    ['below zero', [-3, 4], { from: 0, to: 6, step: 2 }],
  ])('goes in round steps around the values (%s)', (_name, values, axis) => {
    expect(percentAxis(values)).toEqual(axis)
  })
})

describe('moneyAxis', () => {
  // case 05
  it.each([
    [[27200, 15900], { from: 0, to: 30000, step: 10000 }],
    [[640], { from: 0, to: 800, step: 200 }],
    [[27200, -3000], { from: -10000, to: 30000, step: 10000 }],
    [[0], { from: 0, to: 200, step: 50 }],
  ])('starts at zero, with up to four divisions (%o)', (values, axis) => {
    const found = moneyAxis(values)
    expect((found.to - found.from) / found.step).toBeLessThanOrEqual(4)
    if (values[0] !== 0) expect(found).toEqual(axis)
  })
})

describe('plotLines', () => {
  it('places the points of frame 1', () => {
    // case 02
    const { marks, dots, centers } = plotLines(FRAME_1, DESKTOP)

    expect(centers[0]).toBeCloseTo(149.75)
    expect(marks[0]).toEqual({ value: 26, y: 234 })
    expect(marks.at(-1)).toEqual({ value: 34, y: 34 })
    expect(dots[0]!.cmv.y).toBeCloseTo(121.5)
    expect(dots[0]!.forecast!.y).toBeCloseTo(181.5)
    expect(dots[3]!.cmv.y).toBeCloseTo(79)
  })

  it('places the points of frame 13, on a phone', () => {
    const { marks, dots, centers } = plotLines(FRAME_1, PHONE)

    expect(centers[0]).toBeCloseTo(69.25)
    expect(marks[0]!.y).toBe(204)
    expect(dots[0]!.cmv.y).toBeCloseTo(108.375)
  })

  it('dashes what comes from the period before', () => {
    // case 03
    const { segments } = plotLines(FRAME_1, DESKTOP)

    expect(segments.filter(({ line }) => line === 'cmv').map(({ dashed }) => dashed)).toEqual([true, true, false])
    expect(segments.filter(({ line }) => line === 'forecast')).toHaveLength(3)
  })

  it('breaks the line at a cycle without a CMV %', () => {
    const { segments, dots } = plotLines([point(30, 28), point(null, null), point(31, 28), point(32, 29)], DESKTOP)

    expect(segments).toHaveLength(2)
    expect(dots.map(({ index }) => index)).toEqual([0, 2, 3])
  })

  it('paints the area only over the forecast, and stops it where the lines cross', () => {
    // case 04: 4 above, then 4 below: they cross halfway
    const { area } = plotLines([point(32, 28), point(28, 32)], { width: 440, phone: false })

    // Columns of 200 px: centers at 140 and 340, crossing at 240
    expect(area.match(/M/g)).toHaveLength(1)
    expect(area).toMatch(/^M140 [\d.]+L240 [\d.]+L140 [\d.]+Z$/)
    expect(plotLines([point(28, 32), point(32, 28)], { width: 440, phone: false }).area).toMatch(/^M240 [\d.]+L340 [\d.]+L340 [\d.]+Z$/)
    expect(plotLines([point(28, 29), point(27, 29)], DESKTOP).area).toBe('')
  })

  it('puts the larger value over its point and the smaller one under it', () => {
    const { dots } = plotLines([point(32, 28), point(28, 32)], DESKTOP)

    expect(dots[0]!.cmv.labelY).toBeLessThan(dots[0]!.cmv.y)
    expect(dots[0]!.forecast!.labelY).toBeGreaterThan(dots[0]!.forecast!.y)
    expect(dots[1]!.cmv.labelY).toBeGreaterThan(dots[1]!.cmv.y)
    expect(dots[1]!.forecast!.labelY).toBeLessThan(dots[1]!.forecast!.y)
  })

  it('keeps each label at its distance in the frames, and away from a steep line', () => {
    for (const size of [DESKTOP, PHONE]) {
      expect(plotLines(FRAME_1, size).dots.every(({ cmv, forecast }) => Math.abs(cmv.y - cmv.labelY - 12.4) < 0.01 && Math.abs(forecast!.labelY - forecast!.y - 21.4) < 0.01)).toBe(true)
    }

    // Columns of 60 px, with the CMV under the forecast only in the middle
    const { dots, segments } = plotLines([point(32, 28), point(27, 30), point(32, 28)], { width: 220, phone: false })
    const at = (line: string, x: number) => segments.filter((each) => each.line === line && each.x1 <= x && x <= each.x2).map(({ x1, y1, x2, y2 }) => y1 + ((y2 - y1) * (x - x1)) / (x2 - x1))
    const { x, forecast, cmv } = dots[1]!
    for (const side of [x - 21, x + 21]) {
      // The forecast is written over its point, where the CMV climbs; the CMV under it, where nothing falls
      expect(forecast!.labelY).toBeLessThan(Math.min(...at('cmv', side)) - 5)
      expect(cmv.labelY).toBeCloseTo(cmv.y + 21.4)
    }
  })

  it('links both values of a cycle when there are only one or two', () => {
    // Frame 2
    expect(plotLines([point(31.7, 29.1, true), point(32.2, 28.8)], DESKTOP).stems).toHaveLength(2)
    expect(plotLines([point(28, 29)], DESKTOP).stems).toEqual([])
    expect(plotLines(FRAME_1, DESKTOP).stems).toEqual([])
    // Or when nothing is drawn beside it
    expect(plotLines([point(null, null), point(31.7, 29.1), point(null, null), point(31, 28), point(32, 28)], DESKTOP).stems).toHaveLength(1)
  })
})

describe('plotBars', () => {
  it('draws the bars of frame 5', () => {
    const { bars } = plotBars([{ cmv: 15200, previous: true }, { cmv: 15600, previous: true }, { cmv: 15900, previous: false }, { cmv: 27200, previous: false }], DESKTOP) // prettier-ignore

    expect(bars[0]).toMatchObject({ x: 117.25, width: 72, previous: true })
    expect(bars[0]!.y).toBeCloseTo(132.67)
    expect(bars[3]!.y).toBeCloseTo(52.67)
    expect(bars[3]!.height).toBeCloseTo(181.33)
  })

  it('goes down from zero with a negative CMV, and skips a cycle without one', () => {
    const { bars, zero } = plotBars([{ cmv: 27200, previous: false }, { cmv: -3000, previous: false }, { cmv: null, previous: false }], DESKTOP) // prettier-ignore

    expect(bars).toHaveLength(2)
    expect(bars[1]).toMatchObject({ y: zero, down: true })
    expect(bars[1]!.height).toBeCloseTo(15)
    expect(zero).toBe(184)
  })
})
