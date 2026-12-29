import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { h } from 'vue'

import type { RingArc } from '../utils'
import CmvRing from './CmvRing.vue'

const arcs: RingArc[] = [
  { key: 'cmv', from: 0, to: 0.75, tone: 'cmv' },
  { key: 'stock', from: 0.75, to: 1, tone: 'stock' },
]
const overlay = { from: 0.5, to: 1, under: 0.75 }

const ring = (props: Partial<{ arcs: RingArc[]; overlay: typeof overlay | null; tickAtTop: boolean }> = {}) =>
  mount(CmvRing, { props: { arcs, overlay: null, tickAtTop: false, ...props } })

describe('CmvRing', () => {
  it('draws one sector per arc with the color of its tone, and the tick at the top only when asked', () => {
    // Stock-Count 34 · case 14
    const wrapper = ring()
    const paths = wrapper.findAll('[data-part="ring-arc"]')
    expect(paths.map((path) => path.attributes('data-arc'))).toEqual(['cmv', 'stock'])
    expect(paths[0]!.classes()).toContain('fill-primary')
    expect(paths[1]!.classes()).toContain('fill-border-strong')
    expect(wrapper.find('[data-part="ring-tick"]').exists()).toBe(false)
    expect(wrapper.find('[data-part="ring-track"]').exists()).toBe(false)
    expect(wrapper.get('svg').attributes('aria-hidden')).toBe('true')
    expect(ring({ tickAtTop: true }).find('[data-part="ring-tick"]').exists()).toBe(true)
  })

  it('draws a full turn as two arcs, because SVG has no 360 degree arc', () => {
    // Stock-Count 34 · case 19
    const wrapper = ring({ arcs: [{ key: 'unexplained', from: 0, to: 1, tone: 'unexplained' }] })
    expect(wrapper.get('[data-part="ring-arc"]').attributes('d')!.match(/M /g)).toHaveLength(2)
  })

  it('marks the purchases with stripes and a dashed outline, with the light blue only past the CMV', () => {
    // Stock-Count 34 · case 15 (Q5-A)
    const two = mount({ render: () => [h(CmvRing, { arcs, overlay, tickAtTop: true }), h(CmvRing, { arcs, overlay, tickAtTop: true })] })
    const ids = two.findAll('pattern').map((pattern) => pattern.attributes('id'))
    expect(ids).toHaveLength(2)
    expect(new Set(ids).size).toBe(2)

    const wrapper = ring({ overlay })
    const id = wrapper.get('pattern').attributes('id')
    expect(wrapper.get('[data-part="ring-stripes"]').attributes('fill')).toBe(`url(#${id})`)
    expect(wrapper.get('[data-part="ring-outline"]').attributes('stroke-dasharray')).toBe('3 2')
    // From 9 o'clock (the CMV ends there) to the top, not from 6 o'clock (the purchases start there)
    expect(wrapper.get('[data-part="ring-background"]').attributes('d')).toMatch(/^M 0 92 A /)
    expect(wrapper.get('[data-part="ring-stripes"]').attributes('d')).toMatch(/^M 92 184 A /)

    expect(ring({ overlay: { from: 0.5, to: 0.7, under: 0.75 } }).find('[data-part="ring-background"]').exists()).toBe(false)
    expect(ring().find('pattern').exists()).toBe(false)
  })

  it('draws only the track without arcs', () => {
    // Stock-Count 34 · case 16
    const wrapper = ring({ arcs: [] })
    expect(wrapper.find('[data-part="ring-track"]').exists()).toBe(true)
    expect(wrapper.find('[data-part="ring-arc"]').exists()).toBe(false)
  })

  it('shows the center of the ring over it', () => {
    const wrapper = mount(CmvRing, { props: { arcs, overlay: null, tickAtTop: false }, slots: { center: 'R$ 775,70' } })
    expect(wrapper.get('[data-part="ring-center"]').text()).toBe('R$ 775,70')
  })
})
