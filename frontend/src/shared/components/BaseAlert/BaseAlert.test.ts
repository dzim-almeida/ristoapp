import { mount } from '@vue/test-utils'
import { ShieldCheck } from '@lucide/vue'
import { describe, expect, it } from 'vitest'

import BaseAlert from './BaseAlert.vue'

describe('BaseAlert', () => {
  it('announces a live danger alert immediately', () => {
    // case 22
    const wrapper = mount(BaseAlert, {
      props: { tone: 'danger', live: true },
      slots: { default: 'E-mail ou senha incorretos.' },
    })

    expect(wrapper.attributes('role')).toBe('alert')
    expect(wrapper.text()).toContain('E-mail ou senha incorretos.')
    expect(wrapper.find('svg[aria-hidden="true"]').exists()).toBe(true) // default CircleAlert
  })

  it('announces other live tones politely', () => {
    const wrapper = mount(BaseAlert, { props: { tone: 'success', live: true }, slots: { default: 'Ok' } })

    expect(wrapper.attributes('role')).toBe('status')
  })

  it('has no role when it is not live', () => {
    // case 23
    const wrapper = mount(BaseAlert, { props: { tone: 'neutral' }, slots: { default: 'Informativo' } })

    expect(wrapper.attributes('role')).toBeUndefined()
  })

  it('renders the title with the heading font and the badge slot', () => {
    const wrapper = mount(BaseAlert, {
      props: { title: 'Ambiente dedicado', icon: ShieldCheck },
      slots: { default: 'Texto', badge: '<span class="badge">ISOLADO</span>' },
    })

    const title = wrapper.get('[data-part="title"]')
    expect(title.text()).toBe('Ambiente dedicado')
    expect(title.classes()).toContain('font-heading')
    expect(wrapper.get('.badge').text()).toBe('ISOLADO')
  })

  it('shows no icon by default for the neutral tone', () => {
    const wrapper = mount(BaseAlert, { props: { tone: 'neutral' }, slots: { default: 'Texto' } })

    expect(wrapper.find('svg').exists()).toBe(false)
  })
})
