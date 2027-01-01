import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import FlowBar from './FlowBar.vue'

const FULL = 448
const show = (cmv: string, closing: string, largest = 27100) => mount(FlowBar, { props: { cmv, closing, largest, color: 'red' } })

/** Widths in a bar of 448 px. */
function widths(wrapper: ReturnType<typeof show>) {
  const share = (selector: string) => {
    const part = wrapper.find<HTMLElement>(selector)
    return part.exists() ? Number.parseFloat(part.element.style.width) / 100 : 0
  }
  const bar = share('[data-part="bar"]') * FULL
  return { bar, out: bar * share('[data-part="out"]') }
}

describe('FlowBar', () => {
  it('measures the main frame', () => {
    // case 03
    const meat = widths(show('19700.00', '7400.00'))
    expect(Math.abs(meat.bar - 448)).toBeLessThan(1)
    expect(Math.abs(meat.out - 326)).toBeLessThan(1)
    expect(Math.abs(widths(show('7200.00', '4500.00')).bar - 193)).toBeLessThan(1)
    expect(Math.abs(widths(show('200.00', '1100.00')).bar - 22)).toBeLessThan(1)
    expect(show('1.00', '1.00').attributes('aria-hidden')).toBe('true')
  })

  it('keeps a small CMV in sight, whatever its share', () => {
    const wrapper = show('1.00', '1100.00')

    expect(wrapper.get('[data-part="out"]').classes()).toEqual(expect.arrayContaining(['min-w-1.5', 'shrink-0']))
    expect(wrapper.get('[data-part="bar"]').classes()).toContain('min-w-2.5')
  })

  it('has only the outline of the final stock when the CMV is negative', () => {
    const wrapper = show('-400.00', '3400.00')

    expect(wrapper.find('[data-part="out"]').exists()).toBe(false)
    expect(wrapper.find('[data-part="left"]').exists()).toBe(true)
    expect(Math.abs(widths(wrapper).bar - (3400 / 27100) * FULL)).toBeLessThan(1)
  })

  it('has no bar without anything', () => {
    expect(show('0.00', '0.00').find('[data-part="bar"]').exists()).toBe(false)
    expect(show('0.00', '0.00', 0).find('[data-part="bar"]').exists()).toBe(false)
  })
})
