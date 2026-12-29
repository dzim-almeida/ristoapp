import { mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { RESULT_SUMMARY } from '../test-support/fixtures'
import ResultSummaryCards from './ResultSummaryCards.vue'

let wrapper: VueWrapper | undefined

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

describe('ResultSummaryCards', () => {
  it('shows four cards to the admin, and only the counts without the values', () => {
    // Stock-Count 11 · case 10
    const admin = mount(ResultSummaryCards, { props: { summary: RESULT_SUMMARY } })
    expect(admin.get('[data-part="summary-accuracy"]').text()).toBe('Acuracidade86%, acuracidade crítica12 de 14 itens sem divergência')
    // Stock-Count 14 · case 6: the color of the band, below 90%
    expect(admin.get('[data-part="accuracy-value"]').classes()).toContain('text-danger-text')
    expect(admin.get('[data-part="summary-shortage"]').text()).toBe('Faltas−R$ 214,403 itens')
    expect(admin.get('[data-part="summary-surplus"]').text()).toBe('Sobras+R$ 38,001 item')
    expect(admin.get('[data-part="summary-net"]').text()).toBe('Diferença total−R$ 176,401 item sem custo fica fora')
    // Figma (validation, F01n-3): no subtitle when every item has cost
    const withCost = mount(ResultSummaryCards, { props: { summary: { ...RESULT_SUMMARY, items_without_cost: 0 } } })
    expect(withCost.get('[data-part="summary-net"]').text()).toBe('Diferença total−R$ 176,40')

    const { shortage_value: _a, surplus_value: _b, net_value: _c, items_without_cost: _d, ...read } = RESULT_SUMMARY
    const stockist = mount(ResultSummaryCards, { props: { summary: read } })
    expect(stockist.text()).not.toContain('R$')
    expect(stockist.find('[data-part="summary-net"]').exists()).toBe(false)
  })
})
