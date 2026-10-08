import { mount } from '@vue/test-utils'
import { Users } from '@lucide/vue'
import { describe, expect, it } from 'vitest'

import BaseStatCard from './BaseStatCard.vue'

describe('BaseStatCard', () => {
  it('pairs the label and the value, formatted in pt-BR', () => {
    // case 23
    const wrapper = mount(BaseStatCard, { props: { label: 'Total de Colaboradores', value: 1234, icon: Users } })

    expect(wrapper.find('dt').text()).toBe('Total de Colaboradores')
    expect(wrapper.find('dd').text()).toBe('1.234')
  })

  it('shows a skeleton in place of the value while loading', () => {
    // case 24
    const wrapper = mount(BaseStatCard, { props: { label: 'Cozinheiros', value: 3, icon: Users, loading: true } })

    expect(wrapper.find('dd [aria-hidden="true"].animate-pulse').exists()).toBe(true)
    expect(wrapper.find('dd').text()).toBe('')
  })
})

describe('BaseStatCard interactive (UI-05)', () => {
  it('keeps the description list without interactive', () => {
    // case 22
    const wrapper = mount(BaseStatCard, { props: { label: 'Insumos ativos', value: 12, icon: Users } })

    expect(wrapper.element.tagName).toBe('DIV')
    expect(wrapper.find('dt').text()).toBe('Insumos ativos')
    expect(wrapper.find('dd').text()).toBe('12')
    expect(wrapper.find('button').exists()).toBe(false)
  })

  it('renders a toggle button with label and value in spans', async () => {
    // case 23
    const wrapper = mount(BaseStatCard, {
      props: { label: 'Abaixo do mínimo', value: 12, icon: Users, interactive: true, pressed: false },
    })

    const button = wrapper.get('button')
    expect(button.attributes()).toMatchObject({ type: 'button', 'aria-pressed': 'false' })
    expect(wrapper.find('dl').exists()).toBe(false)
    expect(button.findAll('span').map((span) => span.text())).toEqual(expect.arrayContaining(['Abaixo do mínimo', '12']))
    await button.trigger('click')
    expect(wrapper.emitted('click')).toHaveLength(1)
  })

  it('shows the pressed state', () => {
    // case 24
    const wrapper = mount(BaseStatCard, {
      props: { label: 'Abaixo do mínimo', value: 12, icon: Users, interactive: true, pressed: true },
    })

    const button = wrapper.get('button')
    expect(button.attributes('aria-pressed')).toBe('true')
    expect(button.classes()).toEqual(expect.arrayContaining(['bg-primary-soft', 'border-primary-soft-border']))
  })

  it('disables the button while loading', () => {
    // case 25
    const wrapper = mount(BaseStatCard, {
      props: { label: 'Abaixo do mínimo', value: 12, icon: Users, interactive: true, loading: true },
    })

    expect(wrapper.get('button').attributes()).toHaveProperty('disabled')
    expect(wrapper.find('.animate-pulse').exists()).toBe(true)
    expect(wrapper.get('button').text()).not.toContain('12')
  })
})
