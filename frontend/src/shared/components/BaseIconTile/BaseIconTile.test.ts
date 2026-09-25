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
