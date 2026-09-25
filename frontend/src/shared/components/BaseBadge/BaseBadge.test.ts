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
})
