import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { RouterLink } from 'vue-router'

import { ROUTES } from '../constants'
import { NOVEMBER_CHART } from '../test-support/fixtures'
import { mockScreenWidth } from '../test-support/test-screen'
import { testRouter } from '../test-support/test-utils'
import type { DishRow } from '../types'
import DishesChart from './DishesChart.vue'

const FILE = NOVEMBER_CHART.dishes[2]!
/** As many dishes as asked at the same point, and one far away. */
const together = (count: number): DishRow[] => [
  ...Array.from({ length: count }, (_, index) => ({ ...FILE, id: `at-${index}`, name: `Prato ${index + 1}`, cost: `9.${10 + index}`, cmv_percent: '22.0', sold: '10.000' })),
  { ...FILE, id: 'far', name: 'Picanha', cost: '38.00', cmv_percent: '38.8', sold: '10.000' },
]

function show(dishes: DishRow[] = NOVEMBER_CHART.dishes, routes: string[] = Object.values(ROUTES)) {
  const router = testRouter(routes)
  const push = vi.spyOn(router, 'push')
  const wrapper = mount(DishesChart, { props: { dishes, sized: true }, global: { plugins: [router] }, attachTo: document.body })
  const chart = wrapper.get('[role="application"]')
  /** Where the bubble of this drawing order is. */
  const at = (index: number) => {
    const { cx, cy } = wrapper.findAll('[data-part="bubble"]')[index]!.attributes()
    return { clientX: Number(cx), clientY: Number(cy) }
  }
  const tip = () => (wrapper.find('[data-part="tip"]').exists() ? wrapper.get('[data-part="tip"]').text() : null)
  const key = (name: string) => chart.trigger('keydown', { key: name })
  return { wrapper, push, chart, at, tip, key }
}

afterEach(() => {
  vi.unstubAllGlobals()
  document.body.innerHTML = ''
})

describe('DishesChart', () => {
  it('draws a bubble per dish, colored by the health of the API', () => {
    const { wrapper } = show()
    const bubbles = wrapper.findAll('[data-part="bubble"]')

    expect(bubbles).toHaveLength(5)
    expect(bubbles[0]!.attributes('r')).toBe('21')
    expect(bubbles.map((bubble) => bubble.classes().at(-1))).toEqual(['fill-text-body', 'fill-text-body', 'fill-chart-forest', 'fill-primary', 'fill-text-body'])
    expect(wrapper.findAll('[data-part="band"]').map((band) => band.text())).toEqual(['Lucrativo · abaixo de 28%', 'Equilibrado · 28% a 35%', 'Alerta · acima de 35%'])
    expect(wrapper.find('[data-part="over"]').exists()).toBe(false)
  })

  it('tells the dish under the mouse', async () => {
    // case 09
    const { chart, at, tip, wrapper } = show()
    await chart.trigger('pointermove', at(0))
    expect(tip()).toBe('Filé à parmegianaCusto R$ 21,50 · CMV 34,7%312 vendidos')
    expect(wrapper.findAll('[data-part="ring"]')).toHaveLength(1)

    await chart.trigger('pointermove', { clientX: 200, clientY: 40 })
    expect(tip()).toBeNull()

    await chart.trigger('pointermove', at(0))
    await chart.trigger('pointerleave')
    expect(tip()).toBeNull()
  })

  it('leaves out what was sold without sales, and says when a cost is estimated', async () => {
    // case 09
    const { chart, at, tip } = show([{ ...FILE, sold: null, estimated: true }])
    await chart.trigger('pointermove', at(0))

    expect(tip()).toBe('Filé à parmegianaCusto R$ 21,50 · CMV 34,7%Custo estimado pela ficha de hoje')
  })

  it('lists the dishes at the same point, up to five', async () => {
    // case 09
    const four = show(together(4))
    await four.chart.trigger('pointermove', four.at(0))
    expect(four.tip()).toBe('4 pratos neste pontoPrato 1R$ 9,1022,0%Prato 2R$ 9,1122,0%Prato 3R$ 9,1222,0%Prato 4R$ 9,1322,0%')
    expect(four.wrapper.findAll('[data-part="ring"]')).toHaveLength(4)

    const seven = show(together(7))
    await seven.chart.trigger('pointermove', seven.at(0))
    expect(seven.tip()).toContain('7 pratos neste ponto')
    expect(seven.wrapper.findAll('[data-part="tip"] li')).toHaveLength(5)
    expect(seven.tip()).toMatch(/mais 2$/)
  })

  it('opens the recipe of a dish and the item of a resale', async () => {
    // case 10
    const { chart, at, push } = show()
    await chart.trigger('click', at(0))
    expect(push).toHaveBeenCalledWith({ name: 'ficha-tecnica', params: { recipeId: FILE.id } })

    const resale = show([{ ...FILE, kind: 'resale' }])
    await resale.chart.trigger('click', resale.at(0))
    expect(resale.push).toHaveBeenCalledWith({ name: 'estoque-insumo', params: { itemId: FILE.id } })
  })

  it('holds the list of a shared point on a click, with a link per name', async () => {
    const { chart, at, push, tip, wrapper } = show(together(4))
    await chart.trigger('click', at(0))
    await chart.trigger('pointermove', { clientX: 200, clientY: 40 })
    await chart.trigger('pointerleave')

    expect(push).not.toHaveBeenCalled()
    expect(tip()).toContain('4 pratos neste ponto')
    expect(wrapper.getComponent(RouterLink).props('to')).toEqual({ name: 'ficha-tecnica', params: { recipeId: 'at-0' } })

    await wrapper.trigger('keydown', { key: 'Escape' })
    expect(tip()).toBeNull()
  })

  it('shows the touched dish under the chart on a phone, without a tip', async () => {
    // case 11
    mockScreenWidth(390)
    const { chart, at, push, tip, wrapper } = show()
    await chart.trigger('pointermove', at(0))
    expect(wrapper.find('[data-part="chosen"]').exists()).toBe(false)

    await chart.trigger('click', at(0))
    const card = wrapper.get('[data-part="chosen"]')
    expect(card.text()).toBe('Filé à parmegianaCusto R$ 21,50 · CMV 34,7% · 312 vendidos')
    expect(wrapper.getComponent(RouterLink).props('to')).toEqual({ name: 'ficha-tecnica', params: { recipeId: FILE.id } })
    expect(tip()).toBeNull()
    expect(push).not.toHaveBeenCalled()

    await chart.trigger('click', { clientX: 100, clientY: 40 })
    expect(wrapper.find('[data-part="chosen"]').exists()).toBe(false)
  })

  it('lists a shared point under the chart on a phone', async () => {
    mockScreenWidth(390)
    const { chart, at, wrapper } = show(together(7))
    await chart.trigger('click', at(0))

    expect(wrapper.get('[data-part="chosen"]').text()).toContain('7 pratos neste ponto')
    expect(wrapper.findAll('[data-part="chosen"] a')).toHaveLength(5)
  })

  it('walks the dishes with the arrows, in the order of the CMV %', async () => {
    // case 12
    const { key, tip, push, chart, wrapper } = show()
    expect(chart.attributes()).toMatchObject({ tabindex: '0', 'aria-label': 'Gráfico de pratos. Use as setas para andar pelos pratos.' })

    await key('ArrowRight')
    expect(tip()).toContain('Salada Caesar')
    await key('ArrowRight')
    expect(tip()).toContain('Hambúrguer da casa')
    expect(wrapper.get('[aria-live]').text()).toBe('Hambúrguer da casa. Custo R$ 11,20 · CMV 28,7%. 286 vendidos')
    await key('ArrowLeft')
    await key('ArrowLeft')
    expect(tip()).toContain('Salada Caesar')

    await key('Enter')
    expect(push).toHaveBeenCalledWith({ name: 'ficha-tecnica', params: { recipeId: NOVEMBER_CHART.dishes[0]!.id } })
    await key('Escape')
    expect(tip()).toBeNull()
  })

  it('reaches by the keyboard each dish of a shared point', async () => {
    const { key, tip, push } = show(together(4))
    for (const name of ['Prato 1', 'Prato 2', 'Prato 3']) {
      await key('ArrowRight')
      expect(tip()).toContain(name)
    }
    await key('Enter')
    await flushPromises()

    expect(push).toHaveBeenCalledWith({ name: 'ficha-tecnica', params: { recipeId: 'at-2' } })
  })

  it('leads nowhere while the destination does not exist', async () => {
    const { chart, at, push, wrapper } = show(NOVEMBER_CHART.dishes, [])
    await chart.trigger('click', at(0))

    expect(push).not.toHaveBeenCalled()
    expect(wrapper.find('a').exists()).toBe(false)
  })
})
