import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { RouterLink } from 'vue-router'

import { ROUTES } from '../constants'
import { dashboardService } from '../service'
import { NOVEMBER_CHART, NOVEMBER_CHART_WITHOUT_SALES } from '../test-support/fixtures'
import { mockScreenWidth } from '../test-support/test-screen'
import { testRouter } from '../test-support/test-utils'
import type { DishChart } from '../types'
import DishesBlock from './DishesBlock.vue'

const getDishChart = vi.spyOn(dashboardService, 'getDishChart')
const PERIOD = { period: 'month', month: '2026-11' } as const

async function show(chart?: DishChart) {
  if (chart) getDishChart.mockResolvedValue(chart)
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const plugins = [testRouter(Object.values(ROUTES)), [VueQueryPlugin, { queryClient: client }]] as never[]
  const wrapper = mount(DishesBlock, { props: { period: PERIOD }, global: { plugins } })
  await flushPromises()
  return wrapper
}

beforeEach(() => {
  getDishChart.mockReset()
})
afterEach(() => {
  vi.unstubAllGlobals()
})

describe('DishesBlock', () => {
  it.each([
    [NOVEMBER_CHART, 'Todos os pratos ativos', true],
    [{ ...NOVEMBER_CHART, cycles_with_sales: 1 }, 'Todos os pratos ativos, com vendas de 1 de 2 ciclos', true],
    [NOVEMBER_CHART_WITHOUT_SALES, 'Todos os pratos ativos, com os valores das fichas de hoje', false],
  ])('says where the values come from %#', async (chart, description, legend) => {
    // case 06
    const wrapper = await show(chart)

    expect(wrapper.get('header h3').text()).toBe('Pratos')
    expect(wrapper.get('header h3 + p').text()).toBe(description)
    expect(wrapper.text().includes('Tamanho: quantidade vendida')).toBe(legend)
    expect(getDishChart).toHaveBeenCalledWith(PERIOD)
  })

  it('puts the legend of the size under the chart on a phone', async () => {
    mockScreenWidth(390)
    const wrapper = await show(NOVEMBER_CHART)

    expect(wrapper.get('header').text()).not.toContain('Tamanho')
    expect(wrapper.text()).toContain('Tamanho: quantidade vendida')
  })

  it('counts the dishes out of the chart and leads to them', async () => {
    // case 07
    const some = await show({ ...NOVEMBER_CHART, out_of_chart: 3 })
    expect(some.get('footer').text()).toBe('Ver todos os pratos ›3 pratos fora do gráfico, sem custo ou sem preço próprio.Ver quais ›')
    expect(some.findAllComponents(RouterLink).map((link) => link.props('to'))).toEqual([
      { name: 'painel-pratos', query: { periodo: 'mes', mes: '2026-11' } },
      { name: 'painel-pratos', query: { periodo: 'mes', mes: '2026-11', fora: '1' } },
    ])

    expect((await show({ ...NOVEMBER_CHART, out_of_chart: 1 })).get('footer').text()).toContain('1 prato fora do gráfico, sem')
    expect((await show(NOVEMBER_CHART)).get('footer').text()).toBe('Ver todos os pratos ›')
  })

  it('says how many are shown when the API cuts the list', async () => {
    const wrapper = await show({ ...NOVEMBER_CHART, dishes_total: 240 })
    expect(wrapper.get('footer').text()).toContain('Mostrando 5 de 240 pratos.')
  })

  it('says when there is no dish to show, and keeps the footer', async () => {
    // case 08
    const wrapper = await show({ ...NOVEMBER_CHART, dishes: [], dishes_total: 0, out_of_chart: 2 })

    expect(wrapper.text()).toContain('Nenhum prato com custo e preço para mostrar.')
    expect(wrapper.find('svg').exists()).toBe(false)
    expect(wrapper.get('footer').text()).toContain('2 pratos fora do gráfico')
  })

  it('shows its own error, and asks again', async () => {
    getDishChart.mockRejectedValueOnce(new Error('down'))
    const wrapper = await show()
    expect(wrapper.text()).toContain('Não foi possível carregar este bloco')

    getDishChart.mockResolvedValue(NOVEMBER_CHART)
    await wrapper.get('button').trigger('click')
    await flushPromises()
    expect(wrapper.text()).toContain('Todos os pratos ativos')
  })
})
