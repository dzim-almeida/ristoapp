import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import BaseActionBar from './BaseActionBar.vue'

const slots = { start: '<button>Descartar</button>', status: 'Alterações não salvas', end: '<button>Salvar</button>' }

describe('BaseActionBar', () => {
  it('renders start, status and end in this order', () => {
    // case 01
    const wrapper = mount(BaseActionBar, { slots })

    const parts = wrapper.findAll('[data-part]').map((part) => part.attributes('data-part'))
    expect(parts).toEqual(['start', 'status', 'end'])
    expect(wrapper.text()).toContain('Alterações não salvas')
  })

  it('sticks to the bottom by default', () => {
    // case 02
    const wrapper = mount(BaseActionBar, { slots })

    expect(wrapper.classes()).toEqual(expect.arrayContaining(['sticky', 'bottom-4', 'z-10']))
  })

  it('stays in the flow with sticky=false', () => {
    // case 03
    const wrapper = mount(BaseActionBar, { props: { sticky: false }, slots })

    expect(wrapper.classes()).not.toContain('sticky')
    expect(wrapper.classes()).not.toContain('bottom-4')
    expect(wrapper.classes()).not.toContain('z-10')
  })

  it('draws the live status only when the slot is used', () => {
    // case 04
    const withStatus = mount(BaseActionBar, { slots })
    const without = mount(BaseActionBar, { slots: { end: slots.end } })

    expect(withStatus.get('[data-part="status"]').attributes('aria-live')).toBe('polite')
    expect(without.find('[data-part="status"]').exists()).toBe(false)
  })

  it('is a named group only with a label', () => {
    // case 05
    const named = mount(BaseActionBar, { props: { label: 'Ações da compra' }, slots })
    const plain = mount(BaseActionBar, { slots })

    expect(named.attributes('role')).toBe('group')
    expect(named.attributes('aria-label')).toBe('Ações da compra')
    expect(plain.attributes('role')).toBeUndefined()
    expect(plain.attributes('aria-label')).toBeUndefined()
  })

  it('keeps the end actions at the right without a start', () => {
    // case 06
    const wrapper = mount(BaseActionBar, { slots: { end: slots.end } })

    expect(wrapper.get('[data-part="end"]').classes()).toContain('sm:ml-auto')
  })

  it('passes data-part and class to the root', () => {
    // case 07
    const wrapper = mount(BaseActionBar, { attrs: { 'data-part': 'form-bar', class: 'extra' }, slots })

    expect(wrapper.attributes('data-part')).toBe('form-bar')
    expect(wrapper.classes()).toContain('extra')
  })

  it('puts the status above the actions, side by side when they fit, on a phone', () => {
    // Verification of the import, finding 12 (the widths are checked in the browser)
    const wrapper = mount(BaseActionBar, { slots })

    expect(wrapper.get('[data-part="status"]').attributes('class')).toMatch(/max-sm:w-full .*:order-first/)
    expect(wrapper.get('[data-part="start"]').classes()).toContain('max-sm:grow')
    expect(wrapper.get('[data-part="end"]').classes()).toContain('max-sm:grow')
    expect(wrapper.get('[data-part="start"]').element.parentElement!.classList).toContain('flex-wrap')
  })

  it('is found by the floating notice, which sits above it', () => {
    expect(mount(BaseActionBar, { slots }).attributes('data-action-bar')).toBe('')
  })
})
