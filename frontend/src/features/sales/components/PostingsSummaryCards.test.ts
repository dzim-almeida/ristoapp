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

  it('says on the card that the shortfalls can be resolved, only when some are open', () => {
    // User review 2026-11-23: a card that is a link must look like one
    const open = mount(PostingsSummaryCards, { props: { summary: SUMMARY, loading: false, error: false }, global: { plugins: [router(true)] } })
    expect(open.get('[data-part="shortfalls-cta"]').text()).toBe('Resolver')
    expect(open.get('a[data-part="shortfalls-link"]').classes()).toContain('ring-amber-border')

    const none = mount(PostingsSummaryCards, {
      props: { summary: { ...SUMMARY, open_shortfall_items: 0, open_shortfall_postings: 0 }, loading: false, error: false },
      global: { plugins: [router(true)] },
    })
    expect(none.find('[data-part="shortfalls-cta"]').exists()).toBe(false)
  })
})
