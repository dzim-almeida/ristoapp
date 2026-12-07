import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { PRODUCTION_COUNT_EMPTY, PRODUCTION_COUNT_READY } from '../fixtures'

import ReliabilityCard from './ReliabilityCard.vue'

describe('ReliabilityCard', () => {
  it('shows the surplus, the counts, the closing and the note that the kept surplus is out', () => {
    // Dashboard 11 §10, case 4
    const wrapper = mount(ReliabilityCard, { props: { data: PRODUCTION_COUNT_READY.reliability } })

    expect(wrapper.text()).toContain('R$ 320,00')
    expect(wrapper.text()).toContain('Sobras encontradas')
    expect(wrapper.text()).toContain('Fechamento do ciclo · CT-0082 · 29/11 · completa')
    expect(wrapper.text()).toContain('Sobras mantidas na contagem não entram neste valor.')
  })

  it('a closing that ends no cycle: a dash, and "Sem ciclo para comparar"', () => {
    const noCycle = { ...PRODUCTION_COUNT_READY.reliability, surplus_value: null }
    const wrapper = mount(ReliabilityCard, { props: { data: noCycle } })

    expect(wrapper.text()).toContain('—')
    expect(wrapper.text()).toContain('Sem ciclo para comparar')
  })

  it('no complete closing: the empty state', () => {
    const wrapper = mount(ReliabilityCard, { props: { data: PRODUCTION_COUNT_EMPTY.reliability } })

    expect(wrapper.text()).toContain('Nenhuma contagem completa validada')
  })
})
