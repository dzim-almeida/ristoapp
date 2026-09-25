import { mount } from '@vue/test-utils'
import { Star } from '@lucide/vue'
import { describe, expect, it } from 'vitest'

import BaseBadge from './BaseBadge.vue'

describe('BaseBadge', () => {
  it('is informative text: no role and not focusable', () => {
    const wrapper = mount(BaseBadge, { slots: { default: 'Acesso Seguro' } })

    expect(wrapper.text()).toBe('Acesso Seguro')
    expect(wrapper.attributes('role')).toBeUndefined()
    expect(wrapper.attributes('tabindex')).toBeUndefined()
  })

  it('supports pill shape, uppercase and a decorative icon', () => {
    const wrapper = mount(BaseBadge, {
      props: { tone: 'inverse', shape: 'pill', uppercase: true, icon: Star },
      slots: { default: 'Alto padrão de mercado' },
    })

    expect(wrapper.classes()).toEqual(expect.arrayContaining(['rounded-full', 'uppercase']))
    expect(wrapper.get('svg').attributes('aria-hidden')).toBe('true')
  })

  it.each([
    ['sm', ['px-2', 'py-0.5', 'text-2xs', 'rounded-md']],
    ['md', ['px-3', 'py-1.5', 'text-xs', 'rounded-lg']],
  ] as const)('renders the %s size', (size, classes) => {
    const wrapper = mount(BaseBadge, { props: { size }, slots: { default: 'Selo' } })

    expect(wrapper.classes()).toEqual(expect.arrayContaining([...classes]))
  })

  it('has no visible border in the neutral tone', () => {
    const wrapper = mount(BaseBadge, { slots: { default: 'Acesso Seguro' } })

    expect(wrapper.classes()).toContain('border-transparent')
  })
})
