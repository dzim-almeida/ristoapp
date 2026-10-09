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

describe('BaseBadge tones of the team screens (UI-04)', () => {
  it.each([
    ['violet', ['bg-violet-soft', 'border-violet-border', 'text-violet']],
    ['amber', ['bg-amber-soft', 'border-amber-border', 'text-amber']],
    ['info', ['bg-info-soft', 'border-info-border', 'text-info']],
    // UI-04 revision 5: the strongest red, for "Sem estoque" (white on danger, 4.83:1)
    ['danger-solid', ['bg-danger', 'border-danger', 'text-white']],
  ] as const)('renders the %s tone', (tone, classes) => {
    // case 35
    const wrapper = mount(BaseBadge, { props: { tone }, slots: { default: 'Estoquista' } })

    expect(wrapper.classes()).toEqual(expect.arrayContaining([...classes]))
  })

  it('shows a decorative status dot', () => {
    // case 35
    const wrapper = mount(BaseBadge, { props: { tone: 'success', dot: true }, slots: { default: 'Ativo' } })

    const dot = wrapper.get('[data-part="dot"]')
    expect(dot.attributes('aria-hidden')).toBe('true')
    expect(wrapper.text()).toBe('Ativo')
  })
})
