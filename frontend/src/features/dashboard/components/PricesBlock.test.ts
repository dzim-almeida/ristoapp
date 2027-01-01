import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { RouterLink } from 'vue-router'

import { ROUTES } from '../constants'
import { FIVE_PRICES } from '../test-support/fixtures'
import { testRouter } from '../test-support/test-utils'
import type { Purchases } from '../types'
import PricesBlock from './PricesBlock.vue'

type Prices = NonNullable<Purchases['prices']>

function show(prices: Prices | undefined = FIVE_PRICES, routes: string[] = Object.values(ROUTES)) {
  return mount(PricesBlock, {
    props: { prices, period: { period: 'month', month: '2026-11' } },
    global: { plugins: [testRouter(routes)] },
  })
}
const bars = (wrapper: ReturnType<typeof show>) => wrapper.findAll<HTMLElement>('[data-part="bar"]')

describe('PricesBlock', () => {
  it('shows each price that went up, with a bar in proportion to the largest difference', () => {
    // case 06
    const wrapper = show()

    expect(wrapper.get('header').text()).toBe('Preço dos insumosComparado com outubro, maior diferença primeiro')
    const rows = wrapper.findAll('li')
    expect(rows).toHaveLength(5)
    expect(rows[0]!.text()).toBe('Filé mignonSubiu 8,1%R$ 420,00 a maisR$ 62,00 → R$ 67,00 por kg')
    expect(bars(wrapper).map((bar) => bar.element.style.width).slice(0, 2)).toEqual(['100%', '50%'])
    expect(bars(wrapper)[0]!.classes()).toContain('bg-chart-red')
  })

  it('shows a price that went down in green, without a sign', () => {
    const row = { ...FIVE_PRICES.rows[0]!, change_percent: '-9.6', difference: '-210.00' }
    const wrapper = show({ ...FIVE_PRICES, rows: [FIVE_PRICES.rows[0]!, row] })

    expect(wrapper.findAll('li')[1]!.text()).toContain('Baixou 9,6%R$ 210,00 a menos')
    expect(bars(wrapper)[1]!.element.style.width).toBe('50%')
    expect(bars(wrapper)[1]!.classes()).toContain('bg-chart-green')
  })

  it('spreads fewer than five prices over the height of the card', () => {
    expect(show().get('ul').classes()).not.toContain('lg:justify-evenly')
    expect(show({ ...FIVE_PRICES, rows: FIVE_PRICES.rows.slice(0, 3) }).get('ul').classes()).toContain('lg:justify-evenly')
  })

  it('leads to each item, and to all the prices of the same period', () => {
    const links = show().findAllComponents(RouterLink)

    expect(links[0]!.props('to')).toEqual({ name: 'estoque-insumo', params: { itemId: FIVE_PRICES.rows[0]!.item.id } })
    expect(links.at(-1)!.text()).toBe('Ver todos os preços ›')
    expect(links.at(-1)!.props('to')).toEqual({ name: 'painel-precos', query: { periodo: 'mes', mes: '2026-11' } })
    expect(show(FIVE_PRICES, []).find('a').exists()).toBe(false)
  })

  it('says when no price changed, without the footer', () => {
    // case 07
    const wrapper = show({ ...FIVE_PRICES, rows: [], total_items: 0 })

    expect(wrapper.text()).toContain('Nenhuma diferença de preço para mostrar. Só entram insumos comprados antes e agora, por preços diferentes.')
    expect(wrapper.find('footer').exists()).toBe(false)
  })

})

