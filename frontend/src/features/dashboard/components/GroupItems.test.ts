import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { RouterLink } from 'vue-router'

import { ROUTES } from '../constants'
import { dashboardService } from '../service'
import { MEAT_ITEMS, NOVEMBER_CMV } from '../test-support/fixtures'
import { testRouter } from '../test-support/test-utils'
import type { ItemRow, Paginated, PeriodChoice } from '../types'
import GroupsBlock from './GroupsBlock.vue'

const NOVEMBER: PeriodChoice = { period: 'month', month: '2026-11' }
const MEAT = NOVEMBER_CMV.groups!.rows[0]!.group
const getItems = vi.spyOn(dashboardService, 'getItems')

function show() {
  return mount(GroupsBlock, {
    props: { groups: NOVEMBER_CMV.groups!, period: NOVEMBER as PeriodChoice | null },
    global: {
      plugins: [testRouter(Object.values(ROUTES)), [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]],
    },
  })
}
type Block = ReturnType<typeof show>
const toggle = (wrapper: Block, name = 'Carnes') => wrapper.get(`button[aria-label="Ver insumos de ${name}"]`)
async function open(answer: Paginated<ItemRow> = MEAT_ITEMS) {
  getItems.mockResolvedValue(answer)
  const wrapper = show()
  await toggle(wrapper).trigger('click')
  await flushPromises()
  return wrapper
}
const items = (wrapper: Block) => wrapper.findAll('[data-part="item"]').map((item) => item.text().replaceAll('\u00a0', ' '))
const manyItems = (total: number): Paginated<ItemRow> => ({ ...MEAT_ITEMS, meta: { ...MEAT_ITEMS.meta, total_items: total } })

beforeEach(() => {
  getItems.mockReset()
})

describe('GroupItems', () => {
  it('asks for the largest items only when the group opens', async () => {
    // case 07
    const wrapper = await open(manyItems(18))

    expect(getItems).toHaveBeenCalledTimes(1)
    expect(getItems).toHaveBeenCalledWith(NOVEMBER, { groupId: MEAT.id, page: 1, pageSize: 5 })
    expect(items(wrapper)[0]).toBe('CostelaEstoque inicial R$ 4.700 + compras R$ 12.572 · estoque final R$ 4.400R$ 12.87229,9%')
    const links = wrapper.findAllComponents(RouterLink)
    expect(links[0]!.props('to')).toEqual({ name: 'estoque-insumo', params: { itemId: MEAT_ITEMS.data[0]!.item.id } })
    const all = links.find((link) => link.text() === 'Ver os 18 insumos ›')!
    expect(all.props('to')).toEqual({ name: 'painel-insumos', query: { periodo: 'mes', mes: '2026-11', grupo: MEAT.id } })
  })

  it('has no link to the others when all of them are here, and only warns of a negative item', async () => {
    // case 08
    const [first, ...rest] = MEAT_ITEMS.data as [ItemRow, ...ItemRow[]]
    const wrapper = await open({ ...manyItems(4), data: [...rest, { ...first, cmv: '-1440.00', cmv_percent: '-3.9' }] })

    expect(wrapper.text()).not.toContain('Ver os')
    expect(items(wrapper).at(-1)).toBe('CostelaContou mais do que deveria haver. Revise a contagem.−R$ 1.440−3,9%')
  })

  it('shows the error in the group only, and asks again', async () => {
    // case 09
    getItems.mockRejectedValueOnce(new Error('down'))
    const wrapper = show()
    await toggle(wrapper).trigger('click')
    await flushPromises()
    expect(wrapper.text()).toContain('Não foi possível carregar os insumos.')
    expect(wrapper.text()).toContain('Total')

    getItems.mockResolvedValue(MEAT_ITEMS)
    await wrapper.findAll('button').find((button) => button.text() === 'Tentar novamente')!.trigger('click')
    await flushPromises()
    expect(items(wrapper)).toHaveLength(3)
  })

  it('opens by the row or by its button, several at once, and closes with another period', async () => {
    // case 10
    const wrapper = await open()
    expect(toggle(wrapper).attributes('aria-expanded')).toBe('true')
    expect(toggle(wrapper, 'Bebidas').attributes('aria-expanded')).toBe('false')

    await wrapper.findAll('[data-part="line"]')[1]!.trigger('click')
    expect(toggle(wrapper, 'Bebidas').attributes('aria-expanded')).toBe('true')
    expect(toggle(wrapper).attributes('aria-expanded')).toBe('true')

    await wrapper.setProps({ period: null })
    expect(toggle(wrapper).attributes('aria-expanded')).toBe('false')
    expect(items(wrapper)).toEqual([])
  })
})
