import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import BaseCard from './BaseCard.vue'

describe('BaseCard', () => {
  it('renders header, body and footer, with the header separated by a line', () => {
    const wrapper = mount(BaseCard, {
      slots: { header: 'Login Administrativo', default: 'Corpo', footer: 'Rodapé' },
    })

    expect(wrapper.get('[data-part="header"]').classes()).toEqual(
      expect.arrayContaining(['border-b', 'border-divider', 'px-7', 'py-6']),
    )
    expect(wrapper.text()).toContain('Corpo')
    expect(wrapper.get('[data-part="footer"]').text()).toBe('Rodapé')
  })

  it('can be the form itself, with the large radius', () => {
    const wrapper = mount(BaseCard, { props: { as: 'form', size: 'lg' }, slots: { default: 'x' } })

    expect(wrapper.element.tagName).toBe('FORM')
    expect(wrapper.classes()).toContain('rounded-3xl')
  })

  it('omits empty header and footer', () => {
    const wrapper = mount(BaseCard, { slots: { default: 'x' } })

    expect(wrapper.find('[data-part="header"]').exists()).toBe(false)
    expect(wrapper.find('[data-part="footer"]').exists()).toBe(false)
    expect(wrapper.classes()).toContain('rounded-2xl')
  })
})
