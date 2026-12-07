import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import YieldBar from './YieldBar.vue'

describe('YieldBar', () => {
  it('draws the bands in proportion, with the summary for screen readers', () => {
    // Dashboard 11 §10, case 3
    const wrapper = mount(YieldBar, { props: { low: 2, slightlyBelow: 5, onTarget: 13 } })

    expect(wrapper.find('[role="img"]').attributes('aria-label')).toContain('No planejado ou acima: 13')
    const widths = wrapper.findAll('[role="img"] > div').map((bar) => bar.attributes('style'))
    expect(widths).toEqual(['width: 10%;', 'width: 25%;', 'width: 65%;'])
  })

  it('a band with zero leaves the bar but keeps its line in the legend', () => {
    const wrapper = mount(YieldBar, { props: { low: 0, slightlyBelow: 0, onTarget: 4 } })

    expect(wrapper.findAll('[role="img"] > div')).toHaveLength(1)
    expect(wrapper.text()).toContain('Rendimento baixo (mais de 20% a menos)')
    expect(wrapper.text()).toContain('0 ordens')
  })
})
