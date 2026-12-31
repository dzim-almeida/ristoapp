import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { RouterLink } from 'vue-router'

import { BaseSelect } from '@/shared/components'

import { ALL_DISHES } from '../test-support/fixtures'
import { mockService, openList } from '../test-support/test-list'
import DishesListView from './DishesListView.vue'

let service: ReturnType<typeof mockService>
beforeEach(() => {
  service = mockService()
})
afterEach(() => {
  vi.restoreAllMocks()
})

const sorts = (wrapper: Awaited<ReturnType<typeof openList>>['wrapper']) =>
  wrapper.findAllComponents(BaseSelect).at(-1)!.props('options').map(({ label }) => label)

describe('DishesListView', () => {
  it('shows how each dish is, or why there is no CMV %', async () => {
    // case 08
    const { rows, texts, wrapper } = await openList(DishesListView, '/painel/pratos')

    expect(texts('thead th')).toEqual(['Prato', 'Custo de um prato', 'CMV % do prato, ordem decrescente', 'Situação', 'Vendidos'])
    const status = Object.fromEntries(rows().map((row) => [row[0], row[3]]))
    expect(status).toMatchObject({
      'Picanha na chapa': 'Alerta CMV', 'Filé à parmegiana': 'Equilibrado', 'Salada Caesar': 'Lucrativo', 'Rodízio de massas': 'Sem preço próprio', 'Torta de limão': 'Ficha sem custo',
    }) // prettier-ignore
    expect(rows().at(-1)).toEqual(['Torta de limão', '—', '—', 'Ficha sem custo', '38'])
    expect(wrapper.findAllComponents(RouterLink)[1]!.props('to')).toMatchObject({ name: 'ficha-tecnica' })
    expect(sorts(wrapper)).toContain('Mais vendidos')
  })

  it('has neither the units nor their order without sales', async () => {
    service.getDishes.mockResolvedValue({ ...ALL_DISHES, data: ALL_DISHES.data.map((dish) => ({ ...dish, sold: null })) })
    const { texts, wrapper } = await openList(DishesListView, '/painel/pratos')

    expect(texts('thead th')).not.toContain('Vendidos')
    expect(sorts(wrapper)).not.toContain('Mais vendidos')
  })

  it('goes back to the default order when the period has no sales to order by', async () => {
    service.getDishes.mockResolvedValue({ ...ALL_DISHES, data: ALL_DISHES.data.map((dish) => ({ ...dish, sold: null })) })
    const { router } = await openList(DishesListView, '/painel/pratos?periodo=ano&ano=2025&ordem=mais-vendidos')

    expect(router.currentRoute.value.query).toEqual({ periodo: 'ano', ano: '2025' })
  })

  it('says that a cost was estimated', async () => {
    service.getDishes.mockResolvedValue({ ...ALL_DISHES, data: [{ ...ALL_DISHES.data[0]!, estimated: true }] })

    expect((await openList(DishesListView, '/painel/pratos')).rows()[0]![1]).toContain('Custo estimado pela ficha de hoje')
  })

  it('asks only the ones out of the chart with "fora=1"', async () => {
    // case 09
    await openList(DishesListView, '/painel/pratos?fora=1')

    expect(service.getDishes).toHaveBeenCalledWith(null, { search: '', sort: '-cmv_percent', page: 1, pageSize: 20, outOfChart: true })
  })
})
