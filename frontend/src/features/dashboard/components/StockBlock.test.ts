import { mount } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { RouterLink } from 'vue-router'

import { ROUTES } from '../constants'
import { NOVEMBER_CMV } from '../test-support/fixtures'
import { testRouter } from '../test-support/test-utils'
import type { Cmv } from '../types'
import StockBlock from './StockBlock.vue'

const STOCK = NOVEMBER_CMV.stock!

function show(stock: Cmv['stock'], routes: string[] = Object.values(ROUTES)) {
  const router = testRouter(routes)
  const push = vi.spyOn(router, 'push')
  return { push, router, wrapper: mount(StockBlock, { props: { stock }, global: { plugins: [router] } }) }
}

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['Date'], now: new Date('2026-12-10T12:00:00-03:00') })
})

describe('StockBlock', () => {
  it('shows the total, the count and a line per group, and leads to the count', () => {
    // case 11
    const { wrapper } = show(STOCK)

    expect(wrapper.text()).toContain('R$ 20.500')
    expect(wrapper.text()).toContain('Na contagem de 03/12 · CT-0004')
    const first = wrapper.findAll('li')[0]!
    expect(first.text()).toBe('CarnesR$ 7.40036,1%')
    expect(first.get('[aria-hidden]').classes()).toContain('bg-chart-red')
    expect(wrapper.findAll('li')).toHaveLength(6)
    expect(wrapper.findAll('li')[5]!.get('[aria-hidden]').classes()).toContain('bg-chart-teal')

    const link = wrapper.get('a')
    expect(link.text()).toBe('Ver contagem CT-0004 ›')
    expect(wrapper.getComponent(RouterLink).props('to')).toEqual({ name: 'contagem-resultado', params: { executionId: STOCK.count.id } })
  })

  it('draws the map for the eyes only, with the text that fits each block', () => {
    const { wrapper } = show(STOCK)
    const map = wrapper.get('[data-part="map"]')

    expect(map.attributes('aria-hidden')).toBe('true')
    expect(map.findAll('[data-part="block"]').map((block) => block.text())).toEqual([
      'CarnesR$ 7.400', 'BebidasR$ 4.500', 'SecosR$ 3.300', 'HortifrútiR$ 2.100', 'LaticíniosR$ 2.100', 'PreparosR$ 1.100',
    ]) // prettier-ignore
  })

  it('never cuts an amount in the map: it leaves only the name', () => {
    const { wrapper } = show({ ...STOCK, groups: STOCK.groups.map((row) => ({ ...row, value: row.value.replace('.00', '000000.00') })) })

    expect(wrapper.findAll('[data-part="block"]').map((block) => block.text())).toEqual([
      'CarnesR$ 7.400.000.000', 'BebidasR$ 4.500.000.000', 'SecosR$ 3.300.000.000', 'Hortifrúti', 'Laticínios', 'Preparos',
    ]) // prettier-ignore
  })

  it('leaves a small block without its name instead of cutting it', () => {
    const [meat, ...rest] = STOCK.groups
    const named = rest.map((row, index) => ({ ...row, group: { ...row.group, name: index ? 'Bebidas alcoólicas' : 'Sal' }, value: '3500.00' }))
    const { wrapper } = show({ ...STOCK, groups: [{ ...meat!, value: '40000.00' }, ...named] })

    expect(wrapper.findAll('[data-part="block"]').map((block) => block.text())).toEqual([
      'CarnesR$ 40.000', 'Sal', '', 'Bebidas alcoólicasR$ 3.500', 'Bebidas alcoólicasR$ 3.500', '',
    ]) // prettier-ignore
    expect(wrapper.findAll('li')[2]!.text()).toContain('Bebidas alcoólicas')
  })

  it('keeps a negative group in the list without a block, and marks a removed one', () => {
    // case 12
    const long = 'Carnes bovinas, suínas e aves resfriadas do açougue'
    const { wrapper } = show({
      ...STOCK,
      groups: [
        { ...STOCK.groups[0]!, group: { ...STOCK.groups[0]!.group, name: long } },
        { group: { id: '00000000-0000-4000-8000-000000000099', name: 'Embalagens', kind: 'removed', color_position: null }, value: '300.00', percent: '1.5' },
        { ...STOCK.groups[1]!, value: '-40.00', percent: '-0.2' },
      ],
    })
    const rows = wrapper.findAll('li')

    expect(rows[0]!.get('[title]').attributes('title')).toBe(long)
    expect(rows[1]!.text()).toContain('Embalagens (excluído)')
    expect(rows[1]!.get('[aria-hidden]').classes()).toContain('bg-chart-silver')
    expect(rows[2]!.text()).toContain('−R$ 40−0,2%')
    expect(wrapper.findAll('[data-part="block"]')).toHaveLength(2)
  })

  it('offers a new count when there is none', async () => {
    // case 13
    const { wrapper, push } = show(null)

    expect(wrapper.get('h3').text()).toBe('Nenhuma contagem completa')
    expect(wrapper.text()).toContain('Faça uma contagem completa para começar a acompanhar o CMV.')
    await wrapper.get('button').trigger('click')
    expect(push).toHaveBeenCalledWith({ name: 'contagem-nova' })
  })

  it('shows no link to a screen that does not exist', () => {
    expect(show(STOCK, []).wrapper.find('a').exists()).toBe(false)
  })
})
