import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { CONTEXT_8_CYCLES } from '../fixtures'

import CycleSelect from './CycleSelect.vue'

describe('CycleSelect', () => {
  it('shows the chosen cycle on the button (the day after the start cut)', () => {
    const wrapper = mount(CycleSelect, { props: { cycles: CONTEXT_8_CYCLES.cycles, selected: CONTEXT_8_CYCLES.cycles[0].execution_id } })

    expect(wrapper.text()).toContain('Ciclo: 23/11 a 29/11')
  })

  it('the compact label of the losses card has no year and no "Ciclo:"', () => {
    const wrapper = mount(CycleSelect, { props: { cycles: CONTEXT_8_CYCLES.cycles, selected: CONTEXT_8_CYCLES.cycles[0].execution_id, compact: true } })

    expect(wrapper.text()).toContain('23–29/11')
    expect(wrapper.text()).not.toContain('Ciclo:')
  })

  it('renders nothing without a cycle to choose', () => {
    const wrapper = mount(CycleSelect, { props: { cycles: [], selected: 'x' } })

    expect(wrapper.html()).toBe('<!--v-if-->')
  })
})
