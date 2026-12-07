import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { HISTORY_8 } from '../fixtures'

import CountHistoryChart from './CountHistoryChart.vue'

describe('CountHistoryChart', () => {
  it('always draws the 8 places; the empty ones come before the first cycle', () => {
    // Dashboard 14 §12, case 7
    const wrapper = mount(CountHistoryChart, { props: { cycles: HISTORY_8.cycles.slice(0, 3), compact: false, selected: -1 } })

    expect(wrapper.findAll('button[aria-label]')).toHaveLength(3)
    expect(wrapper.findAll('li[aria-hidden="true"]')).toHaveLength(5)
  })

  it('on small screens it shows 4 cycles, and tapping one emits its position in the whole history', async () => {
    const wrapper = mount(CountHistoryChart, { props: { cycles: HISTORY_8.cycles, compact: true, selected: 7 } })

    expect(wrapper.findAll('button[aria-label]')).toHaveLength(4)
    await wrapper.findAll('button[aria-label]')[0].trigger('click')
    expect(wrapper.emitted('select')?.[0]).toEqual([4])
  })

  it('a negative cycle is a zero bar, with its real value in the label', () => {
    const negative = { ...HISTORY_8.cycles[0], value: '-120.00' }
    const wrapper = mount(CountHistoryChart, { props: { cycles: [negative], compact: false, selected: -1 } })

    expect(wrapper.text()).toContain('-R$ 120')
    expect(wrapper.find('.bg-chart-real').attributes('style')).toContain('height: 0%')
  })

  it('the tip shows on hover, with the cycle and the variation, and closes on Esc', async () => {
    // Dashboard 14 §12, case 8
    const wrapper = mount(CountHistoryChart, { props: { cycles: HISTORY_8.cycles, compact: false, selected: -1 } })
    await wrapper.findAll('button[aria-label]')[7].trigger('mouseenter')
    expect(wrapper.find('[role="tooltip"]').text()).toContain('CMV Real R$ 13.400,00')

    await wrapper.find('.relative').trigger('keydown', { key: 'Escape' })
    expect(wrapper.find('[role="tooltip"]').exists()).toBe(false)
  })
})
