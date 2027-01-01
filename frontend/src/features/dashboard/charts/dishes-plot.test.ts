import { describe, expect, it } from 'vitest'

import type { DishRow } from '../types'
import { nearestBubble, plotDishes, samePoint, walkOrder } from './dishes-plot'

const DESKTOP = { width: 918, height: 322, phone: false }
let next = 0
const dish = (cmv_percent: string, cost: string, sold: string | null = null, name = 'Prato'): DishRow => ({
  kind: 'dish', id: String((next += 1)), name, cost, cmv_percent, health: 'balanced', sold, estimated: false, issue: null,
}) // prettier-ignore

describe('plotDishes', () => {
  it('places the CMV % and the cost in the scale of the main frame', () => {
    // case 02
    const { bubbles, costs, percents, bands } = plotDishes([dish('28.0', '10.00'), dish('35.0', '0.00'), dish('46.3', '44.00')], DESKTOP)

    expect(bubbles[0]!.x).toBeCloseTo(434.8, 1)
    expect(bubbles[0]!.y).toBeCloseTo(247.6, 1)
    expect(bubbles[1]!.x).toBeCloseTo(586, 1)
    expect(bubbles[1]!.y).toBe(302)
    expect(costs.map(({ value }) => value)).toEqual([0, 10, 20, 30, 40, 50])
    expect(costs.at(-1)!.y).toBe(30)
    expect(percents.map(({ value }) => value)).toEqual([10, 20, 28, 35, 40, 50])
    expect(bands.map(({ health }) => health)).toEqual(['profitable', 'balanced', 'alert'])
    expect(bands[1]!.label.width).toBeCloseTo(149.2, 1)
  })

  it('makes the area follow what was sold', () => {
    // case 03
    const radius = (dishes: DishRow[], size = DESKTOP) => plotDishes(dishes, size).bubbles.map(({ r }) => Number(r.toFixed(1)))

    expect(radius([dish('20', '1', '312.000'), dish('20', '1', '148.000'), dish('20', '1', '0.000')])).toEqual([21, 15.2, 6.5])
    expect(radius([dish('20', '1'), dish('30', '1')])).toEqual([6.5, 6.5])

    const many = Array.from({ length: 51 }, (_, index) => dish('20', '1', index ? '0.000' : '10.000'))
    expect(radius(many).slice(0, 2)).toEqual([15, 5])
    expect(radius(many.map((row) => ({ ...row, sold: null })))[0]).toBe(5)
    expect(radius(many.slice(0, 2), { width: 316, height: 280, phone: true })).toEqual([15, 5])
  })

  it('keeps what is out of the scale at its ends', () => {
    // case 04
    const low = plotDishes([dish('8.0', '5.00')], DESKTOP)
    expect(low.bubbles[0]!.x).toBe(52.5)
    expect(low.over).toBeNull()

    const high = plotDishes([dish('62.0', '5.00'), dish('50.0', '5.00')], DESKTOP)
    expect(high.over).toEqual({ x: 846, center: 878 })
    expect(high.bubbles.map(({ x }) => x)).toEqual([878, 846])
    expect(plotDishes([dish('50.0', '5.00')], DESKTOP).bubbles[0]!.x).toBe(903.5)
    expect(high.percents.map(({ value }) => value)).not.toContain(50)
  })

  it('keeps the whole bubble of a dish that costs almost nothing off the axes', () => {
    const { bubbles, left, base } = plotDishes([dish('2.4', '0.12', '340'), dish('30.0', '60.00', '10')], DESKTOP)

    expect(bubbles[0]!.x - bubbles[0]!.r).toBe(left)
    expect(bubbles[0]!.y + bubbles[0]!.r).toBe(base)
  })

  it('drops the mark that would touch its neighbour on a phone', () => {
    const { percents } = plotDishes([dish('20', '5.00')], { width: 316, height: 280, phone: true })
    expect(percents.map(({ value }) => value)).toEqual([10, 20, 28, 35, 50])
  })

  it('leaves out a dish without a cost or a CMV %, and works without any', () => {
    expect(plotDishes([{ ...dish('20', '5.00'), cmv_percent: null }], DESKTOP).bubbles).toEqual([])
    expect(plotDishes([], DESKTOP).costs).toHaveLength(2)
  })

  it('draws the largest first and finds the ones at the same point', () => {
    // case 05: 21.6 px per point of CMV %
    const { bubbles } = plotDishes(
      [dish('22.0', '9.20', '10', 'Bruschetta'), dish('22.3', '9.20', '90', 'Caldo'), dish('22.4', '9.20', '50', 'Pastel'), dish('30.0', '9.20', '20', 'Risoto')],
      DESKTOP,
    )
    const names = (list: typeof bubbles) => list.map((bubble) => bubble.dish.name)

    expect(names(bubbles)).toEqual(['Caldo', 'Pastel', 'Risoto', 'Bruschetta'])
    expect(names(walkOrder(bubbles))).toEqual(['Bruschetta', 'Caldo', 'Pastel', 'Risoto'])
    expect(names(samePoint(bubbles, bubbles[0]!))).toEqual(['Bruschetta', 'Caldo', 'Pastel'])
    expect(names(samePoint(bubbles, bubbles[3]!))).toEqual(['Bruschetta', 'Caldo'])
  })

  it('reaches a bubble up to 12 px from its border', () => {
    const { bubbles } = plotDishes([dish('28.0', '10.00')], DESKTOP)
    const { x, y, r } = bubbles[0]!

    expect(nearestBubble(bubbles, { x: x + r + 12, y })).toBe(bubbles[0])
    expect(nearestBubble(bubbles, { x: x + r + 13, y })).toBeNull()
  })
})
