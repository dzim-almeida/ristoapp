import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import BaseField from '../BaseField/BaseField.vue'
import BaseDecimalInput from './BaseDecimalInput.vue'

/** Focus first, then type: the library needs the focus to parse the text (UI-05 §6.2). */
async function type(wrapper: VueWrapper, text: string) {
  const input = wrapper.get('input')
  await input.trigger('focus')
  ;(input.element as HTMLInputElement).value = text
  await input.trigger('input')
  await flushPromises()
}

function lastEmitted(wrapper: VueWrapper): unknown {
  const events = wrapper.emitted('update:modelValue') ?? []
  return events.at(-1)?.[0]
}

function shown(wrapper: VueWrapper): string {
  return (wrapper.get('input').element as HTMLInputElement).value
}

describe('BaseDecimalInput', () => {
  it.each([
    ['1.200', 3, false, '1,2'],
    ['20.000', 3, false, '20'],
    ['129.00', 2, true, '129,00'],
  ])('shows the value it starts with (%s)', async (value, places, fixed, shown) => {
    // UI-05 revision 7: the saved minimum, maximum and package factor came empty
    const wrapper = mount(BaseDecimalInput, { props: { places, fixed, modelValue: value }, attachTo: document.body })
    await flushPromises()

    expect((wrapper.get('input').element as HTMLInputElement).value).toBe(shown)
    expect(wrapper.emitted('update:modelValue')).toBeUndefined()
    wrapper.unmount()
  })

  it('emits fixed-point text and shows pt-BR', async () => {
    // case 07
    const wrapper = mount(BaseDecimalInput, { props: { places: 3 }, attachTo: document.body })

    await type(wrapper, '1234,567')

    expect(lastEmitted(wrapper)).toBe('1234.567')
    expect(shown(wrapper)).toBe('1.234,567')
    wrapper.unmount()
  })

  it('pads the emitted text to the places', async () => {
    // case 08
    const wrapper = mount(BaseDecimalInput, { props: { places: 3 }, attachTo: document.body })

    await type(wrapper, '1,5')

    expect(lastEmitted(wrapper)).toBe('1.500')
    wrapper.unmount()
  })

  it('shows every place when fixed', async () => {
    // case 09
    const wrapper = mount(BaseDecimalInput, { props: { places: 2, fixed: true }, attachTo: document.body })

    await type(wrapper, '129,5')
    await wrapper.get('input').trigger('blur')
    await flushPromises()

    expect(lastEmitted(wrapper)).toBe('129.50')
    expect(shown(wrapper)).toBe('129,50')
    wrapper.unmount()
  })

  it('emits null when cleared', async () => {
    // case 10
    const wrapper = mount(BaseDecimalInput, { props: { places: 3, modelValue: '1.500' }, attachTo: document.body })
    await flushPromises()

    await type(wrapper, '')

    expect(lastEmitted(wrapper)).toBeNull()
    wrapper.unmount()
  })

  it('shows a value set from outside and clears with null', async () => {
    // case 11
    const wrapper = mount(BaseDecimalInput, { props: { places: 3, modelValue: '45.500' } })
    await flushPromises()
    expect(shown(wrapper)).toBe('45,5')

    await wrapper.setProps({ modelValue: null })
    await flushPromises()
    expect(shown(wrapper)).toBe('')
  })

  it('keeps the text through a re-render without focus', async () => {
    // case 12
    const wrapper = mount(BaseDecimalInput, { props: { places: 3 }, attachTo: document.body })
    await type(wrapper, '12,5')
    await wrapper.get('input').trigger('blur')
    await flushPromises()
    const emittedBefore = wrapper.emitted('update:modelValue')?.length ?? 0

    await wrapper.setProps({ invalid: true })
    await flushPromises()

    expect(shown(wrapper)).toBe('12,5')
    expect(wrapper.emitted('update:modelValue')?.length ?? 0).toBe(emittedBefore)
    wrapper.unmount()
  })

  it('shows the suffix as decorative text', () => {
    // case 13
    const wrapper = mount(BaseDecimalInput, { props: { suffix: 'KG' } })

    const suffix = wrapper.get('[data-part="suffix"]')
    expect(suffix.text()).toBe('KG')
    expect(suffix.attributes('aria-hidden')).toBe('true')
  })

  it('takes invalid and description from the field', () => {
    // case 14
    const wrapper = mount(BaseField, {
      props: { label: 'Estoque mínimo (kg)', error: 'Informe o estoque mínimo.' },
      slots: { default: '<BaseDecimalInput />' },
      global: { components: { BaseDecimalInput } },
    })

    const input = wrapper.get('input')
    expect(input.attributes('aria-invalid')).toBe('true')
    expect(input.attributes('aria-describedby')).toBeTruthy()
  })

  it('sets the numeric keyboard attributes and forwards the others', () => {
    // case 15
    const wrapper = mount(BaseDecimalInput, { attrs: { name: 'min_stock', 'aria-label': 'Mínimo' } })

    expect(wrapper.get('input').attributes()).toMatchObject({
      inputmode: 'decimal',
      autocomplete: 'off',
      type: 'text',
      name: 'min_stock',
      'aria-label': 'Mínimo',
    })
  })

  it('aligns the text to the end', () => {
    // case 16
    expect(mount(BaseDecimalInput, { props: { alignEnd: true } }).get('input').classes()).toContain('text-right')
  })

  it('ignores letters', async () => {
    // case 17
    const wrapper = mount(BaseDecimalInput, { props: { places: 3 }, attachTo: document.body })

    await type(wrapper, 'abc')

    expect(lastEmitted(wrapper) ?? null).toBeNull()
    wrapper.unmount()
  })
})
