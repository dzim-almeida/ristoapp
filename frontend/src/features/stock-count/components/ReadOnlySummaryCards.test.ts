import { mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { RESULT_SUMMARY } from '../test-support/fixtures'
import ReadOnlySummaryCards from './ReadOnlySummaryCards.vue'

let wrapper: VueWrapper | undefined

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

describe('ReadOnlySummaryCards', () => {
  it('shows the four cards of the stockist, without R$', () => {
    // Stock-Count 12 · case 17
    const { shortage_value: _a, surplus_value: _b, net_value: _c, items_without_cost: _d, ...read } = RESULT_SUMMARY
    const cards = mount(ReadOnlySummaryCards, { props: { summary: read } })
    expect(cards.get('[data-part="summary-accuracy"]').text()).toBe('Acuracidade86%, acuracidade crítica12 de 14 itens sem divergência')
    // Stock-Count 14 · case 6
    expect(cards.get('[data-part="accuracy-value"]').attributes('data-band')).toBe('critical')
    expect(cards.get('[data-part="summary-divergent"]').text()).toBe('Com divergência43 faltas e 1 sobra')
    expect(cards.get('[data-part="summary-counted"]').text()).toBe('Contados14de 15 itens')
    expect(cards.get('[data-part="summary-excluded"]').text()).toBe('Excluídos1pelo administrador')
    expect(cards.text()).not.toContain('R$')
  })
})
