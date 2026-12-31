import { mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { RouterLink } from 'vue-router'

import { ROUTES } from '../constants'
import { FOUR_CYCLES, FOUR_CYCLES_IN_MONEY, THREE_MONTHS } from '../test-support/fixtures'
import { mockScreenWidth } from '../test-support/test-screen'
import { testRouter } from '../test-support/test-utils'
import { resultLines, type Results } from '../utils'
import ResultsTable from './ResultsTable.vue'

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['Date'], now: new Date('2026-12-10T12:00:00-03:00') })
})
afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

function show(results: Results, routes: string[] = Object.values(ROUTES)) {
  return mount(ResultsTable, {
    props: { lines: resultLines(results), money: results.chart_unit === 'money', monthly: results.chart_by === 'month' },
    global: { plugins: [testRouter(routes)] },
  })
}

describe('ResultsTable', () => {
  it('lists the cycles from the newest to the oldest, each one leading to itself', () => {
    // case 12
    const wrapper = show(FOUR_CYCLES)
    const rows = wrapper.findAll('[data-part="cycle"]')

    expect(rows.map((row) => row.text())).toEqual([
      'CT-0021 · 03/1209/11 a 03/12R$ 20.500R$ 27.20032,2%10,7% do CMV',
      'CT-0018 · 09/1126/10 a 09/11R$ 19.600R$ 15.90031,7%8,2% do CMV',
    ])
    expect(wrapper.getComponent(RouterLink).props('to')).toEqual({
      name: 'contagem-ciclo', params: { executionId: FOUR_CYCLES.cycles[3]!.count.id },
    }) // prettier-ignore
    expect(show(FOUR_CYCLES, []).find('a').exists()).toBe(false)
  })

  it('shows the days in place of the percents without sales', () => {
    expect(show(FOUR_CYCLES_IN_MONEY).findAll('[data-part="cycle"]')[0]!.text()).toBe('CT-0021 · 03/1209/11 a 03/1224R$ 20.500R$ 27.200')
  })

  it('leads nowhere from the sum of a month and from the total', () => {
    const wrapper = show(THREE_MONTHS)

    expect(wrapper.get('[data-part="month"]').text()).toBe('Novembro2 ciclosR$ 20.500R$ 43.10032,0%9,7% do CMV')
    expect(wrapper.get('[data-part="total"]').text()).toBe('Total6 ciclosR$ 20.500R$ 103.40031,2%8,6% do CMV')
    expect(wrapper.findAll('[data-part="month"] a, [data-part="total"] a')).toEqual([])
  })

  it('has two lines per cycle on a phone', () => {
    // case 13
    mockScreenWidth(390)

    expect(show(FOUR_CYCLES).findAll('li').map((row) => row.text())).toEqual([
      'CT-0021 · 03/1209/11 a 03/12R$ 27.200CMV 32,2%', 'CT-0018 · 09/1126/10 a 09/11R$ 15.900CMV 31,7%',
    ]) // prettier-ignore
    expect(show(FOUR_CYCLES_IN_MONEY).get('li').text()).toBe('CT-0021 · 03/1209/11 a 03/12R$ 27.20024 dias')
  })
})
