import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { SALES_MENU_NO_SALES, SALES_MENU_READY } from '../fixtures'

import SalesPerformanceCard from './SalesPerformanceCard.vue'

const base = SALES_MENU_READY

describe('SalesPerformanceCard', () => {
  it('shows the cycle and the top five; the "least sold" switch only with more than five groups', () => {
    // Dashboard 10 §9, case 3
    const wrapper = mount(SalesPerformanceCard, { props: { performance: base.performance!, cycle: base.cycle, categories: base.category_options, category: null } })

    expect(wrapper.text()).toContain('Unidades vendidas · ciclo 23/11 a 29/11')
    expect(wrapper.text()).not.toContain('Menos vendidos')
  })

  it('shows the switch when there is a bottom list', () => {
    const many = { ...base.performance!, total_groups: 8, bottom: base.performance!.top }
    const wrapper = mount(SalesPerformanceCard, { props: { performance: many, cycle: base.cycle, categories: base.category_options, category: null } })

    expect(wrapper.text()).toContain('Menos vendidos')
  })

  it('no sale in the cycle: the empty state, not the ranking', () => {
    const perf = SALES_MENU_NO_SALES.performance!
    const wrapper = mount(SalesPerformanceCard, { props: { performance: perf, cycle: base.cycle, categories: base.category_options, category: null } })

    expect(wrapper.text()).toContain('Nenhuma venda lançada neste ciclo')
    expect(wrapper.text()).not.toContain('un.')
  })

  it('partial coverage says the days and the postings out of the cycle', () => {
    const partial = { ...base.performance!, state: 'partial' as const, coverage: { covered_days: 5, days: 7, gaps: [], missing_days: [] }, left_out_postings: 2 }
    const wrapper = mount(SalesPerformanceCard, { props: { performance: partial, cycle: base.cycle, categories: base.category_options, category: null } })

    expect(wrapper.text()).toContain('5 de 7 dias com vendas lançadas · 2 lançamentos fora do ciclo')
  })
})
