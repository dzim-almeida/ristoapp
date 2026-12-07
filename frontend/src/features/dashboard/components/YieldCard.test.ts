import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { PRODUCTION_COUNT_EMPTY, PRODUCTION_COUNT_READY } from '../fixtures'

import YieldCard from './YieldCard.vue'

describe('YieldCard', () => {
  it('shows "N de M" with the three bands and their counts, and no percent or recipe list', () => {
    // Dashboard 11 §10, cases 1 and 2
    const wrapper = mount(YieldCard, { props: { data: PRODUCTION_COUNT_READY.yield } })

    expect(wrapper.text()).toContain('7 de 20')
    expect(wrapper.text()).toContain('ordens renderam menos que o planejado')
    expect(wrapper.text()).toContain('Rendimento baixo (mais de 20% a menos)')
    expect(wrapper.text()).toContain('2 ordens')
    expect(wrapper.find('.text-3xl').text()).not.toContain('%')
  })

  it('no order in the cycle: the empty state, not the counts', () => {
    const wrapper = mount(YieldCard, { props: { data: PRODUCTION_COUNT_EMPTY.yield } })

    expect(wrapper.text()).toContain('Nenhuma ordem concluída no ciclo')
    expect(wrapper.text()).not.toContain('de 0')
  })
})
