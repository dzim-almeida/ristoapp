import { mount } from '@vue/test-utils'
import { ArrowRight, Plus } from '@lucide/vue'
import { describe, expect, it } from 'vitest'

import BaseButton from './BaseButton.vue'

describe('BaseButton', () => {
  it('is type="button" by default', () => {
    // case 01
    const wrapper = mount(BaseButton, { slots: { default: 'Salvar' } })

    expect(wrapper.get('button').attributes('type')).toBe('button')
  })

  it('keeps an explicit submit type', () => {
    const wrapper = mount(BaseButton, { props: { type: 'submit' }, slots: { default: 'Salvar' } })

    expect(wrapper.get('button').attributes('type')).toBe('submit')
  })

  it('shows a spinner, is busy and ignores clicks while loading', async () => {
    // case 02
    const wrapper = mount(BaseButton, { props: { loading: true }, slots: { default: 'Salvar' } })

    await wrapper.get('button').trigger('click')

    expect(wrapper.find('[role="status"]').exists()).toBe(true)
    expect(wrapper.get('button').attributes('aria-busy')).toBe('true')
    expect(wrapper.emitted('click')).toBeUndefined()
    // Text stays in the layout, so the width does not change
    expect(wrapper.text()).toContain('Salvar')
  })

  it('does not submit a form while loading', async () => {
    const wrapper = mount(
      { components: { BaseButton }, template: '<form @submit.prevent="submitted = true"><BaseButton type="submit" loading>Enviar</BaseButton></form>', data: () => ({ submitted: false }) },
    )

    await wrapper.get('button').trigger('click')

    expect(wrapper.vm.submitted).toBe(false)
  })

  it('is natively disabled and ignores clicks', async () => {
    // case 03
    const wrapper = mount(BaseButton, { props: { disabled: true }, slots: { default: 'Salvar' } })

    await wrapper.get('button').trigger('click')

    expect(wrapper.get('button').attributes()).toHaveProperty('disabled')
    expect(wrapper.emitted('click')).toBeUndefined()
  })

  it('emits click when enabled', async () => {
    const wrapper = mount(BaseButton, { slots: { default: 'Salvar' } })

    await wrapper.get('button').trigger('click')

    expect(wrapper.emitted('click')).toHaveLength(1)
  })

  it('renders the trailing icon after the text, hidden from screen readers', () => {
    // case 04
    const wrapper = mount(BaseButton, {
      props: { trailingIcon: ArrowRight },
      slots: { default: 'Entrar no sistema' },
    })

    const children = wrapper.get('button').element.children
    const last = children[children.length - 1]
    expect(last.tagName.toLowerCase()).toBe('svg')
    expect(last.getAttribute('aria-hidden')).toBe('true')
    expect(wrapper.get('button').text()).toBe('Entrar no sistema')
  })

  it('replaces the leading icon with the spinner while loading', () => {
    const wrapper = mount(BaseButton, {
      props: { leadingIcon: Plus, loading: true },
      slots: { default: 'Adicionar' },
    })

    expect(wrapper.findAll('svg')).toHaveLength(1) // the spinner, not the icon
    expect(wrapper.find('[role="status"]').exists()).toBe(true)
  })

  it('has a dashed neutral outline and the brand color only on hover with variant="dashed"', () => {
    // UI 17 · case 12
    const wrapper = mount(BaseButton, { props: { variant: 'dashed' }, slots: { default: 'Adicionar grupo' } })

    const classes = wrapper.get('button').classes()
    expect(classes).toEqual(
      expect.arrayContaining([
        'border',
        'border-dashed',
        'border-border-strong',
        'text-text-body',
        'hover:border-primary',
        'hover:bg-primary-soft',
        'hover:text-primary',
      ]),
    )
    expect(classes).not.toContain('bg-primary')
  })

  it('keeps the icon, the disabled state and the spinner with variant="dashed"', async () => {
    // UI 17 · case 13
    const withIcon = mount(BaseButton, {
      props: { variant: 'dashed', leadingIcon: Plus },
      slots: { default: 'Adicionar grupo' },
    })
    expect(withIcon.get('button').element.firstElementChild?.tagName.toLowerCase()).toBe('svg')

    const disabled = mount(BaseButton, { props: { variant: 'dashed', disabled: true }, slots: { default: 'Adicionar' } })
    await disabled.get('button').trigger('click')
    expect(disabled.get('button').attributes()).toHaveProperty('disabled')
    expect(disabled.get('button').classes()).toContain('disabled:opacity-60')
    expect(disabled.emitted('click')).toBeUndefined()

    const loading = mount(BaseButton, {
      props: { variant: 'dashed', leadingIcon: Plus, loading: true },
      slots: { default: 'Adicionar' },
    })
    expect(loading.find('[role="status"]').exists()).toBe(true)
    expect(loading.get('button').attributes('aria-busy')).toBe('true')
  })
})
