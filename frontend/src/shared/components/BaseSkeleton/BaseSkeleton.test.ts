import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import BaseSkeleton from './BaseSkeleton.vue'

describe('BaseSkeleton', () => {
  it('is decorative and stops pulsing with reduced motion', () => {
    // case 37
    const wrapper = mount(BaseSkeleton)

    expect(wrapper.attributes('aria-hidden')).toBe('true')
    expect(wrapper.classes()).toContain('animate-pulse')
    expect(wrapper.classes()).toContain('motion-reduce:animate-none')
  })

  it('takes the width and height classes', () => {
    const wrapper = mount(BaseSkeleton, { props: { shape: 'circle', width: 'size-9', height: 'size-9' } })

    expect(wrapper.classes()).toContain('rounded-full')
    expect(wrapper.classes()).toContain('size-9')
  })
})
