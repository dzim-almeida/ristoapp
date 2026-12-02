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

  it('centers one line of text at the middle of the icon tile', () => {
    // UI 10 · case 1
    const wrapper = mount(BaseAlert, { props: { icon: ShieldCheck }, slots: { default: 'Uma linha' } })

    expect(wrapper.get('[data-part="body"]').classes()).toEqual(expect.arrayContaining(['min-h-8', 'justify-center']))
  })

  it('keeps the body at the top without the icon tile', () => {
    // UI 10 · case 2
    const plain = mount(BaseAlert, { slots: { default: 'Texto' } })
    const danger = mount(BaseAlert, { props: { tone: 'danger' }, slots: { default: 'Texto' } })

    expect(plain.get('[data-part="body"]').classes()).not.toContain('min-h-8')
    expect(danger.get('[data-part="body"]').classes()).not.toContain('min-h-8')
  })

  it('draws the warning tone in amber, with its icon, announced politely', () => {
    // UI 10 · case 3
    const wrapper = mount(BaseAlert, { props: { tone: 'warning', live: true }, slots: { default: 'Atenção' } })

    expect(wrapper.classes()).toEqual(expect.arrayContaining(['border-amber-border', 'bg-amber-soft', 'text-amber']))
    expect(wrapper.find('svg[aria-hidden="true"]').exists()).toBe(true)
    expect(wrapper.attributes('role')).toBe('status')
  })

  it('draws the info tone in blue, with its icon, announced politely', () => {
    // Settings 05 revision 2: "Confirme os parâmetros do restaurante"
    const wrapper = mount(BaseAlert, { props: { tone: 'info', live: true }, slots: { default: 'Confirme' } })

    expect(wrapper.classes()).toEqual(expect.arrayContaining(['border-info-border', 'bg-info-soft', 'text-info']))
    expect(wrapper.find('svg[aria-hidden="true"]').exists()).toBe(true)
    expect(wrapper.attributes('role')).toBe('status')
  })

  it('puts an action at the right only when given', () => {
    // UI 14 · case 13
    const withAction = mount(BaseAlert, { props: { tone: 'warning', title: 'Atrasado' }, slots: { default: 'Texto', actions: '<button>Lançar vendas</button>' } })
    expect(withAction.get('[data-part="actions"]').text()).toBe('Lançar vendas')
    expect(withAction.element.lastElementChild?.getAttribute('data-part')).toBe('actions')
    const without = mount(BaseAlert, { props: { tone: 'warning' }, slots: { default: 'Texto' } })
    expect(without.find('[data-part="actions"]').exists()).toBe(false)
    expect(without.classes()).not.toContain('flex-wrap')
  })
})
