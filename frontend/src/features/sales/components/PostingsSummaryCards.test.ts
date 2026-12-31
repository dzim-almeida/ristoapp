import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { SUMMARY } from '../fixtures'
import type { PostingsSummary } from '../types'
import PostingsSummaryCards from './PostingsSummaryCards.vue'

const mountCards = (summary: PostingsSummary | null, extra: Record<string, unknown> = {}) =>
  mount(PostingsSummaryCards, {
    props: { summary, loading: false, error: false, title: 'Todas as vendas lançadas', filtered: false, ...extra },
  })
const cards = (wrapper: ReturnType<typeof mountCards>) =>
  wrapper.findAllComponents({ name: 'BaseStatCard' }).map((card) => {
    const caption = card.find('[data-part="caption"]')
    return [card.props('label'), card.props('value'), caption.exists() ? caption.text() : undefined]
  })

describe('PostingsSummaryCards', () => {
  it('shows the four cards of one range, under its title', () => {
    // Sales 41 · case 07
    const wrapper = mountCards(SUMMARY, { title: 'Vendas de dezembro/2026', filtered: true })

    const section = wrapper.get('section')
    expect(wrapper.get(`#${section.attributes('aria-labelledby')}`).text()).toBe('Vendas de dezembro/2026')
    expect(wrapper.get(`#${section.attributes('aria-labelledby')}`).attributes('aria-live')).toBe('polite')
    expect(cards(wrapper)).toEqual([
      ['Faturamento', 'R$ 98.210,00', undefined],
      ['Consumo esperado', 'R$ 18.432,50', 'Pelas fichas do dia de cada lançamento'],
      ['Com ficha ou revenda', '92%', 'do faturamento'],
      ['Lançamentos', 6, 'Confirmados'],
    ])
    expect(wrapper.findAllComponents({ name: 'BaseStatCard' }).every((card) => card.props('compact'))).toBe(true)
    expect(wrapper.text()).toContain('Lançamentos que começam antes ou terminam depois entram inteiros.')
    expect(mountCards(SUMMARY).text()).not.toContain('entram inteiros')
  })

  it.each([
    [1, 0, '1 lançamento a confirmar'],
    [2, 0, '2 lançamentos a confirmar'],
    [0, 1, '1 sem faturamento'],
    [0, 3, '3 sem faturamento'],
    [1, 2, '1 lançamento a confirmar · 2 sem faturamento'],
    [0, 0, undefined],
  ])('says %i to be confirmed and %i without revenue', (pending, without, caption) => {
    const wrapper = mountCards({ ...SUMMARY, postings_value_pending: pending, postings_without_value: without })

    expect(cards(wrapper)[0]![2]).toBe(caption)
  })

  it('shows "—" without any revenue and when the cards failed', () => {
    const empty = mountCards({ ...SUMMARY, total_revenue: null, covered_percent: null, postings: 0, consumption_value: '0.00' })
    expect(cards(empty).map(([, value]) => value)).toEqual(['—', 'R$ 0,00', '—', 0])

    const failed = mountCards(null, { error: true })
    expect(cards(failed).map(([, value]) => value)).toEqual(['—', '—', '—', '—'])
  })
})
