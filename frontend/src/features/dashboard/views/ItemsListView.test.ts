import { flushPromises } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { RouterLink } from 'vue-router'

import { ALL_ITEMS, NOVEMBER_CMV } from '../test-support/fixtures'
import { mockService, openList } from '../test-support/test-list'
import { mockScreenWidth } from '../test-support/test-screen'
import ItemsListView from './ItemsListView.vue'

let service: ReturnType<typeof mockService>
beforeEach(() => {
  service = mockService()
})
afterEach(() => {
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})

const MEAT = NOVEMBER_CMV.groups!.rows[0]!
const PREPARATIONS = NOVEMBER_CMV.groups!.rows.at(-1)!
const FIRST = ALL_ITEMS.data[0]!

describe('ItemsListView', () => {
  it('lists the items of the group in the URL', async () => {
    // case 05
    const { texts, rows, wrapper } = await openList(ItemsListView, `/painel/insumos?grupo=${MEAT.group.id}&ordem=maior-compra`)

    expect(texts('thead th')).toEqual(['Insumo', 'Grupo', 'Estoque inicial', 'Compras, ordem decrescente', 'Estoque final', 'CMV', '% do CMV'])
    expect(rows()[0]![1]).toBe('Carnes')
    expect(rows()[0]!.slice(2)).toHaveLength(5)
    expect(texts('[data-part="range"]')).toEqual([`Exibindo 1 a ${ALL_ITEMS.data.length} de 186 insumos`])
    expect(service.getItems).toHaveBeenCalledWith(null, { search: '', sort: '-purchases_value', page: 1, pageSize: 20, groupId: MEAT.group.id })
    expect(wrapper.findAllComponents(RouterLink)[1]!.props('to')).toEqual({ name: 'estoque-insumo', params: { itemId: FIRST.item.id } })
  })

  it('goes back to every group when the period does not have the one in the URL', async () => {
    const { router } = await openList(ItemsListView, '/painel/insumos?grupo=3fa85f64-5717-4562-b3fc-2c963f66afa6')

    expect(router.currentRoute.value.query).toEqual({})
  })

  it('shows the groups without search nor pages, each one leading to its items', async () => {
    // case 06
    const { wrapper, rows, router } = await openList(ItemsListView, '/painel/insumos?periodo=ultimo-ciclo&ver=grupos')

    expect(rows()).toHaveLength(6)
    expect(rows()[0]).toEqual(['Carnes', 'R$ 7.700', 'R$ 19.400', 'R$ 7.400', 'R$ 19.700', '45,7%'])
    expect(rows()[5]).toEqual(['PreparosProduzido R$ 9.100 · saiu R$ 9.300', 'R$ 1.300', '—', 'R$ 1.100', 'R$ 200', '0,5%'])
    expect(wrapper.find('input[type="search"]').exists()).toBe(false)
    expect(wrapper.find('[data-part="range"]').exists()).toBe(false)
    expect(service.getItems).not.toHaveBeenCalled()

    await wrapper.get('tbody a').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value).toMatchObject({ name: 'painel-insumos', query: { periodo: 'ultimo-ciclo', grupo: MEAT.group.id } })
  })

  it('writes what the columns do not say, for the account to add up', async () => {
    // case 07
    service.getItems.mockResolvedValue({
      ...ALL_ITEMS,
      data: [
        { ...FIRST, cost_adjustments_value: '300.00' },
        { ...FIRST, item: { ...FIRST.item, id: '00000000-0000-4000-8000-000000000901' }, cmv: '-150.00' },
        { ...FIRST, ...PREPARATIONS, item: { id: '00000000-0000-4000-8000-000000000902', name: 'Molho da casa' }, cmv: '-150.00' },
      ],
    })
    const { rows } = await openList(ItemsListView, '/painel/insumos')

    // The group is in the name for a tablet, and in its own column from there on
    expect(rows()[0]![0]).toBe(`${FIRST.item.name}Carnes+ ajuste de custo R$ 300`)
    expect(rows()[1]![0]).toBe(`${FIRST.item.name}CarnesContou mais do que deveria haver. Revise a contagem.`)
    expect(rows()[2]![0]).toBe('Molho da casaPreparosProduzido R$ 9.100 · saiu R$ 9.300')
    expect(rows()[2]![3]).toBe('—')
  })

  it('shows cards on a phone', async () => {
    mockScreenWidth(390)
    const { wrapper, texts } = await openList(ItemsListView, '/painel/insumos')

    expect(wrapper.find('table').exists()).toBe(false)
    expect(texts('[data-part="card"]')[0]).toMatch(new RegExp(`^${FIRST.item.name}.*Grupo.*Carnes`, 's'))
  })
})
