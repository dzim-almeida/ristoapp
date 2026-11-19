import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { SHORTFALLS_ROUTE_NAME } from '../constants'
import { SUMMARY } from '../fixtures'
import PostingsSummaryCards from './PostingsSummaryCards.vue'

function router(withShortfalls = false) {
  const stub = { render: () => null }
  return createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', component: stub },
      ...(withShortfalls ? [{ path: '/vendas/divergencias', name: SHORTFALLS_ROUTE_NAME, component: stub }] : []),
    ],
  })
}

describe('PostingsSummaryCards', () => {
  it('shows the four cards of the frame', () => {
    // Sales 10 · case 08
    const wrapper = mount(PostingsSummaryCards, { props: { summary: SUMMARY, loading: false, error: false }, global: { plugins: [router()] } })
    const cards = wrapper.findAllComponents({ name: 'BaseStatCard' })

    expect(cards.map((card) => [card.props('label'), card.props('value'), card.props('caption')])).toEqual([
      ['Lançamentos no mês', 6, 'Último: 03/11 a 09/11'],
      ['Consumo no período', 'R$ 18.432,50', 'Custo médio do momento'],
      ['Cobertura da receita', '92%', 'Último lançamento'],
      ['Divergências abertas', '7 insumos', 'Em 3 lançamentos'],
    ])
    expect(wrapper.find('a').exists()).toBe(false)
  })

  it('shows "—" when the cards failed, and links the shortfalls when the route exists', () => {
    // Sales 10 · case 08
    const failed = mount(PostingsSummaryCards, { props: { summary: null, loading: false, error: true }, global: { plugins: [router()] } })
    expect(failed.findAllComponents({ name: 'BaseStatCard' }).map((card) => card.props('value'))).toEqual(['—', '—', '—', '—'])

    const linked = mount(PostingsSummaryCards, { props: { summary: SUMMARY, loading: false, error: false }, global: { plugins: [router(true)] } })
    expect(linked.get('a[data-part="shortfalls-link"]').attributes('href')).toBe('/vendas/divergencias')
  })
})
