import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { BaseStatCard } from '@/shared/components'

import { OVERVIEW } from '../test-support/fixtures'
import OverviewStatCards from './OverviewStatCards.vue'

describe('OverviewStatCards', () => {
  it('shows the four indicators', () => {
    // Stock-Count 07 · case 14
    const wrapper = mount(OverviewStatCards, { props: { overview: OVERVIEW, loading: false, error: false } })

    const cards = wrapper.findAllComponents(BaseStatCard)
    expect(cards.map((card) => [card.props('label'), card.props('value')])).toEqual([
      ['Programadas hoje', 4],
      ['Em andamento', 2],
      ['Aguardando validação', 3],
      ['Concluídas no mês', 18],
    ])
    expect(cards.map((card) => card.props('tone'))).toEqual(['brand', 'amber', 'violet', 'success'])
  })

  it('shows "—" when the indicators failed', () => {
    // Stock-Count 07 · case 14
    const wrapper = mount(OverviewStatCards, { props: { overview: null, loading: false, error: true } })

    expect(wrapper.findAllComponents(BaseStatCard).map((card) => card.props('value'))).toEqual(['—', '—', '—', '—'])
  })

  it('shows the skeleton while loading', () => {
    const wrapper = mount(OverviewStatCards, { props: { overview: null, loading: true, error: false } })

    expect(wrapper.findAllComponents(BaseStatCard).every((card) => card.props('loading'))).toBe(true)
  })
})
