import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { SUMMARY } from '../fixtures'
import PostingsSummaryCards from './PostingsSummaryCards.vue'

const labels = (wrapper: ReturnType<typeof mount>) =>
  wrapper.findAllComponents({ name: 'BaseStatCard' }).map((card) => [card.props('label'), card.props('value'), card.props('caption')])

describe('PostingsSummaryCards', () => {
  it('shows the three cards of the frame K01, with no shortfalls card and no caption (pending item 1)', () => {
    // Sales 21 · case 5
    const wrapper = mount(PostingsSummaryCards, { props: { summary: SUMMARY, loading: false, error: false } })

    expect(labels(wrapper)).toEqual([
      ['Lançamentos no mês', 6, undefined],
      ['Consumo esperado', 'R$ 18.432,50', undefined],
      ['Faturamento com ficha ou revenda', '92%', undefined],
    ])
    expect(wrapper.text()).not.toContain('Divergências')
    expect(wrapper.find('a').exists()).toBe(false)
  })

  it('shows "—" when the cards failed', () => {
    // Sales 10 · case 08
    const failed = mount(PostingsSummaryCards, { props: { summary: null, loading: false, error: true } })

    expect(failed.findAllComponents({ name: 'BaseStatCard' }).map((card) => card.props('value'))).toEqual(['—', '—', '—'])
  })
})
