import { mount } from '@vue/test-utils'
import { Star } from '@lucide/vue'
import { describe, expect, it } from 'vitest'

import BaseIconTile from './BaseIconTile.vue'

describe('BaseIconTile', () => {
  it('is decorative and sized', () => {
    const wrapper = mount(BaseIconTile, { props: { icon: Star, size: 'sm' } })

    expect(wrapper.attributes('aria-hidden')).toBe('true')
    expect(wrapper.classes()).toContain('size-8')
  })

  it('uses the neutral tone on demand', () => {
    const wrapper = mount(BaseIconTile, { props: { icon: Star, tone: 'neutral' } })

    expect(wrapper.classes()).toEqual(expect.arrayContaining(['bg-surface', 'size-10']))
  })
})

describe('BaseIconTile tones of the team screens (UI-04)', () => {
  it.each([
    ['violet', ['bg-violet-soft', 'border-violet-border', 'text-violet']],
    ['amber', ['bg-amber-soft', 'border-amber-border', 'text-amber']],
  ] as const)('renders the %s tone', (tone, classes) => {
    // case 36
    const wrapper = mount(BaseIconTile, { props: { icon: Star, tone } })

    expect(wrapper.classes()).toEqual(expect.arrayContaining([...classes]))
  })
})

describe('BaseIconTile looks of the Movements Figma (UI-07)', () => {
  it('renders the soft and solid looks in the success tone', () => {
    // UI-07 case 04
    const soft = mount(BaseIconTile, { props: { icon: Star, tone: 'success', look: 'soft', size: 'sm' } })
    const solid = mount(BaseIconTile, { props: { icon: Star, tone: 'success', look: 'solid', size: 'sm' } })

    expect(soft.classes()).toEqual(expect.arrayContaining(['bg-success-soft', 'text-success', 'rounded-lg']))
    expect(soft.classes()).not.toContain('border')
    expect(solid.classes()).toEqual(expect.arrayContaining(['bg-success', 'text-white', 'rounded-lg']))
  })

  it('keeps the outline look by default', () => {
    // UI-07 case 05
    const wrapper = mount(BaseIconTile, { props: { icon: Star, tone: 'brand' } })

    expect(wrapper.classes()).toEqual(expect.arrayContaining(['rounded-xl', 'border', 'bg-primary-soft']))
  })
})

describe('BaseIconTile info tone (UI 22)', () => {
  it('is the info color on the neutral tile in the soft look', () => {
    // case 3
    const wrapper = mount(BaseIconTile, { props: { icon: Star, tone: 'info', look: 'soft' } })

    expect(wrapper.classes()).toEqual(expect.arrayContaining(['bg-surface-subtle', 'text-info']))
  })
})
