import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import DonutChart from './DonutChart.vue'

describe('DonutChart', () => {
  it('draws one arc per category with value, and a summary for screen readers', () => {
    // Dashboard 09 §10, cases 2 and 3
    const wrapper = mount(DonutChart, {
      props: {
        total: 'R$ 48.000,00',
        slices: [
          { name: 'A', value: '3000.00', color: 'bg-chart-real' },
          { name: 'B', value: '1000.00', color: 'bg-chart-green' },
          { name: 'C', value: '0.00', color: 'bg-chart-blue' },
        ],
      },
    })

    expect(wrapper.findAll('circle')).toHaveLength(3)
    expect(wrapper.find('svg').attributes('aria-label')).toBe('Valor total R$ 48.000,00 distribuído por categoria')
    expect(wrapper.find('svg').attributes('role')).toBe('img')
  })

  it('no category: only the track', () => {
    expect(mount(DonutChart, { props: { total: 'R$ 0,00', slices: [] } }).findAll('circle')).toHaveLength(1)
  })
})
