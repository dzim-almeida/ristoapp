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
    // UI-07: the value is 20 px, the suffix 12 px
    expect(suffix.classes()).toContain('text-xs')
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

describe('BaseStatCard in the Movements Figma (UI-07)', () => {
  it('has the label, value and icon of the Figma', () => {
    // UI-07 case 06
    const wrapper = mount(BaseStatCard, {
      props: { label: 'Total de entradas', value: 'R$ 1.500,00', icon: Users, tone: 'success' },
    })

    expect(wrapper.get('dt').classes()).toEqual(
      expect.arrayContaining(['text-2xs', 'font-semibold', 'uppercase', 'tracking-wider', 'text-text-muted']),
    )
    expect(wrapper.get('dd').classes()).toEqual(expect.arrayContaining(['text-xl', 'font-bold']))
    const tile = wrapper.getComponent({ name: 'BaseIconTile' })
    expect([tile.props('look'), tile.props('size'), tile.props('tone')]).toEqual(['soft', 'sm', 'success'])
    expect(wrapper.classes()).toEqual(expect.arrayContaining(['items-start', 'p-5', 'border-border/80']))
    expect(wrapper.classes()).not.toContain('shadow-field')
  })

  it('shows a caption under the value only when given', () => {
    // Sales 10 (user decision 2026-11-19): "Último: 03/11 a 09/11" under the value of the sales cards
    const plain = mount(BaseStatCard, { props: { label: 'Lançamentos no mês', value: 6, icon: Users } })
    expect(plain.find('[data-part="caption"]').exists()).toBe(false)

    const wrapper = mount(BaseStatCard, { props: { label: 'Lançamentos no mês', value: 6, icon: Users, caption: 'Último: 03/11 a 09/11' } })
    const caption = wrapper.get('[data-part="caption"]')
    expect(caption.text()).toBe('Último: 03/11 a 09/11')
    expect(caption.classes()).toEqual(expect.arrayContaining(['text-xs', 'text-text-muted']))
    expect(wrapper.classes()).toContain('h-full')
  })

  it('takes a caption slot in place of the caption text', () => {
    // Shared questions of the count series (2026-12-04): "contado há…" inside the card (I02)
    const wrapper = mount(BaseStatCard, {
      props: { label: 'Saldo atual', value: '2 kg', icon: Users, caption: 'ignored' },
      slots: { caption: '<span class="text-amber">contado há 3 dias</span>' },
    })

    const caption = wrapper.get('[data-part="caption"]')
    expect(caption.text()).toBe('contado há 3 dias')
    expect(caption.find('.text-amber').exists()).toBe(true)
  })

  it('keeps a long amount on one line when asked to fit, and only then', () => {
    const card = (value: string, fit?: boolean) => mount(BaseStatCard, { props: { label: 'Faturamento', value, icon: Users, fit } }).get('dd').classes()

    expect(card('R$ 1.234.567,89', true)).toEqual(expect.arrayContaining(['whitespace-nowrap', 'text-base']))
    expect(card('R$ 9.266,92', true)).toEqual(expect.arrayContaining(['whitespace-nowrap', 'text-xl']))
    expect(card('R$ 1.234.567,89')).not.toContain('whitespace-nowrap')
  })
})

describe('BaseStatCard size lg (UI 22)', () => {
  const card = (props: Record<string, unknown> = {}) =>
    mount(BaseStatCard, { props: { label: 'CMV do período', value: 'R$ 43.100', icon: Users, ...props } })

  it('keeps the current card without a size', () => {
    // case 1
    expect(card().html()).toBe(card({ size: 'md' }).html())
    expect(card().classes()).toContain('p-5')
    expect(card().get('dd').classes()).toContain('text-xl')
    expect(card().getComponent({ name: 'BaseIconTile' }).classes()).not.toContain('max-lg:hidden')
  })

  it('has a 24 px value and no icon below lg', () => {
    // case 1
    const wrapper = card({ size: 'lg' })

    expect(wrapper.classes()).toEqual(expect.arrayContaining(['p-4.5', 'max-sm:p-3.5']))
    expect(wrapper.classes()).not.toContain('p-5')
    expect(wrapper.get('dd').classes()).toEqual(expect.arrayContaining(['text-2xl', 'max-sm:text-xl']))
    expect(wrapper.getComponent({ name: 'BaseIconTile' }).classes()).toContain('max-lg:hidden')
  })

  it('takes a long amount one size down, on one line', () => {
    // case 2
    const value = card({ size: 'lg', fit: true, value: 'R$ 1.216.500,00' }).get('dd')

    expect(value.classes()).toEqual(expect.arrayContaining(['whitespace-nowrap', 'text-xl', 'max-sm:text-base']))
    expect(value.classes()).not.toContain('text-2xl')
    expect(card({ size: 'lg', fit: true }).get('dd').classes()).toContain('text-2xl')
  })

  it('keeps the height of the value line while loading', () => {
    expect(card({ size: 'lg', loading: true }).get('dd .animate-pulse').classes()).toEqual(expect.arrayContaining(['h-8', 'max-sm:h-7']))
  })
})
