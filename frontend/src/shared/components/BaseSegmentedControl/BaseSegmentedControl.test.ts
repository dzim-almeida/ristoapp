import { mount } from '@vue/test-utils'
import { Keyboard, ScanLine } from '@lucide/vue'
import { describe, expect, it } from 'vitest'

import BaseSegmentedControl from './BaseSegmentedControl.vue'

const options = [
  { value: 'total', label: 'Valor total' },
  { value: 'unit', label: 'Preço por kg' },
]

describe('BaseSegmentedControl', () => {
  it('is a radio group with the checked option marked', () => {
    // case 18
    const wrapper = mount(BaseSegmentedControl, {
      props: { options, modelValue: 'total', legend: 'Forma do custo' },
    })

    const group = wrapper.get('[role="radiogroup"]')
    expect(group.attributes('aria-label')).toBe('Forma do custo')
    const radios = wrapper.findAll('[role="radio"]')
    expect(radios.map((radio) => radio.text())).toEqual(['Valor total', 'Preço por kg'])
    expect(radios[0]!.attributes('aria-checked')).toBe('true')
    expect(radios[0]!.classes()).toContain('bg-surface')
    expect(radios[1]!.attributes('aria-checked')).toBe('false')
  })

  it('emits the value of the clicked option', async () => {
    // case 19
    const wrapper = mount(BaseSegmentedControl, { props: { options, modelValue: 'total' } })

    await wrapper.findAll('[role="radio"]')[1]!.trigger('click')

    expect(wrapper.emitted('update:modelValue')?.at(-1)).toEqual(['unit'])
  })

  it('blocks every option while disabled', async () => {
    // UI-05 revision 5: the cost mode waits for the unit of the item
    const wrapper = mount(BaseSegmentedControl, { props: { options, modelValue: 'total', disabled: true } })

    const radios = wrapper.findAll('[role="radio"]')
    expect(radios.every((radio) => radio.attributes('disabled') !== undefined)).toBe(true)
    await radios[1]!.trigger('click')
    expect(wrapper.emitted('update:modelValue')).toBeUndefined()
  })

  it('stretches with block', () => {
    // case 20
    const wrapper = mount(BaseSegmentedControl, { props: { options, modelValue: 'total', block: true } })

    expect(wrapper.classes()).toContain('w-full')
    expect(wrapper.findAll('[role="radio"]').every((radio) => radio.classes().includes('flex-1'))).toBe(true)
  })

  it('is horizontal for the arrow keys', () => {
    // case 21: the arrows themselves are checked in the browser (docs/components/learn)
    const wrapper = mount(BaseSegmentedControl, { props: { options, modelValue: 'total' } })

    expect(wrapper.get('[role="radiogroup"]').attributes('aria-orientation')).toBe('horizontal')
  })

  it('breaks a label into lines with wrap, and keeps the ellipsis by default', () => {
    // audit ISSUE-002 / ISSUE-010: the option shows the whole label on a phone
    const label = 'Insumo semi-preparado'
    const wrapped = mount(BaseSegmentedControl, {
      props: { options: [{ value: 'semi', label }, options[0]!], modelValue: 'semi', wrap: true },
    })
    const plain = mount(BaseSegmentedControl, {
      props: { options: [{ value: 'semi', label }, options[0]!], modelValue: 'semi' },
    })

    const [wrappedOption] = wrapped.findAll('[role="radio"]')
    expect(wrappedOption!.classes()).toEqual(expect.arrayContaining(['whitespace-normal', 'h-auto']))
    expect(wrappedOption!.classes()).not.toContain('truncate')
    expect(plain.findAll('[role="radio"]')[0]!.classes()).toContain('truncate')
  })

  it('cuts a long label with an ellipsis and keeps it whole in the title', () => {
    // UI-07 case 01
    const label = 'Preço por Caixa de papelão com 24 unidades de 1 kg'
    const wrapper = mount(BaseSegmentedControl, {
      props: { options: [{ value: 'unit', label }, options[0]!], modelValue: 'unit' },
    })

    const [long] = wrapper.findAll('[role="radio"]')
    expect(long!.classes()).toEqual(expect.arrayContaining(['min-w-0', 'truncate']))
    expect(long!.attributes('title')).toBe(label)
    expect(wrapper.get('[role="radiogroup"]').classes()).toContain('max-w-full')
  })

  it('draws an optional icon before the label', () => {
    // Shared questions of the count series (2026-12-04): the icons of the A04 and L01 frames
    const withIcons = [
      { value: 'scan', label: 'Ler QR Code', icon: ScanLine },
      { value: 'type', label: 'Digitar código', icon: Keyboard },
      { value: 'plain', label: 'Sem ícone' },
    ]
    const wrapper = mount(BaseSegmentedControl, { props: { options: withIcons, modelValue: 'scan' } })

    const radios = wrapper.findAll('[role="radio"]')
    expect(radios.map((radio) => radio.findAll('svg[aria-hidden="true"]').length)).toEqual([1, 1, 0])
    expect(radios[0]!.text()).toBe('Ler QR Code')
  })
})
