import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { LOSSES_SUMMARY } from '../fixtures'
import DeclaredLossesSummaryCards from './DeclaredLossesSummaryCards.vue'

describe('DeclaredLossesSummaryCards', () => {
  it('says the card "Maiores que a saída" is about the last complete count', () => {
    // Stock-Count 32 · case 8 (dashboard decision 72)
    const wrapper = mount(DeclaredLossesSummaryCards, { props: { summary: LOSSES_SUMMARY, loading: false, error: false, admin: true } })

    const card = wrapper.findAll('li').find((node) => node.text().includes('Maiores que a saída'))!
    expect(card.text()).toContain('na última contagem completa')
  })
})
