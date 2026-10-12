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

  it('fills the height of its cell and shows a smaller suffix beside the value', () => {
    // UI-05 revision 6: cards of a row keep one height; "R$ 10,75 / kg" no longer wraps
    const wrapper = mount(BaseStatCard, { props: { label: 'Custo médio', value: 'R$ 10,75', suffix: '/ kg', icon: Users } })

    expect(wrapper.classes()).toContain('h-full')
    const suffix = wrapper.get('[data-part="suffix"]')
    expect(suffix.text()).toBe('/ kg')
    expect(suffix.classes()).toContain('text-sm')
    expect(wrapper.get('dd').text().replace(/\s+/g, ' ')).toBe('R$ 10,75 / kg')
  })

  it('shows a skeleton in place of the value while loading', () => {
    // case 24
    const wrapper = mount(BaseStatCard, { props: { label: 'Cozinheiros', value: 3, icon: Users, loading: true } })

    expect(wrapper.find('dd [aria-hidden="true"].animate-pulse').exists()).toBe(true)
    expect(wrapper.find('dd').text()).toBe('')
  })
})

describe('BaseStatCard is an indicator only (UI-05 revision 8)', () => {
  it('is a description list, never a button', () => {
    // case 22; the toggle variant (cases 23 to 25) left with the "Abaixo do mínimo" button
    const wrapper = mount(BaseStatCard, { props: { label: 'Insumos ativos', value: 12, icon: Users } })

    expect(wrapper.element.tagName).toBe('DIV')
    expect(wrapper.find('dt').text()).toBe('Insumos ativos')
    expect(wrapper.find('dd').text()).toBe('12')
    expect(wrapper.find('button').exists()).toBe(false)
    expect(Object.keys(wrapper.props())).not.toContain('interactive')
  })
})
