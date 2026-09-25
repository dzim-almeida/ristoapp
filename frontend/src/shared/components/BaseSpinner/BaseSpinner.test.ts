import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import BaseSpinner from './BaseSpinner.vue'

describe('BaseSpinner', () => {
  it('is a status with a visually hidden label', () => {
    // case 25
    const wrapper = mount(BaseSpinner)

    const status = wrapper.get('[role="status"]')
    expect(status.get('.sr-only').text()).toBe('Carregando')
    expect(status.get('svg').attributes('aria-hidden')).toBe('true')
  })

  it('accepts a custom label and size', () => {
    const wrapper = mount(BaseSpinner, { props: { label: 'Enviando', size: 'lg' } })

    expect(wrapper.get('.sr-only').text()).toBe('Enviando')
    expect(wrapper.get('svg').classes()).toContain('size-8')
  })
})
