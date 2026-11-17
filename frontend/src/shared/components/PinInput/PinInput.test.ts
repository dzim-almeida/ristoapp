import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { nextTick, ref } from 'vue'

import PinInput from './PinInput.vue'

function mountWith(initial = '', props: Record<string, unknown> = {}) {
  const pin = ref(initial)
  const wrapper = mount({
    components: { PinInput },
    setup: () => ({ pin, props }),
    template: '<PinInput v-model="pin" label="PIN de Marcos" v-bind="props" @complete="(value) => $emit(\'done\', value)" />',
    emits: ['done'],
  })
  return { wrapper, pin, input: wrapper.get('input') }
}

describe('PinInput', () => {
  it('ignores a letter and keeps only digits', async () => {
    // UI 11 · case 1
    const { pin, input } = mountWith()
    await input.setValue('1a2b')
    expect(pin.value).toBe('12')
    expect((input.element as HTMLInputElement).value).toBe('12')
  })

  it('emits complete with the value on the fourth digit', async () => {
    // UI 11 · case 2
    const { wrapper, input } = mountWith()
    await input.setValue('482')
    expect(wrapper.emitted('done')).toBeUndefined()
    await input.setValue('4821')
    expect(wrapper.emitted('done')).toEqual([['4821']])
  })

  it('also completes when the pad fills the model, once', async () => {
    const { wrapper, pin } = mountWith('482')
    pin.value = '4821'
    await nextTick()
    pin.value = '4821'
    await nextTick()
    expect(wrapper.emitted('done')).toEqual([['4821']])
  })

  it('masks the digits, names the field and announces the position', async () => {
    const { wrapper, input } = mountWith('48')
    expect(input.attributes('type')).toBe('password')
    expect(input.attributes('inputmode')).toBe('numeric')
    expect(input.attributes('autocomplete')).toBe('off')
    expect(input.attributes('aria-label')).toBe('PIN de Marcos')
    expect(wrapper.get(`#${input.attributes('aria-describedby')}`).text()).toBe('Dígito 2 de 4')
  })

  it('keeps the system keyboard closed when the on-screen pad types', () => {
    const { input } = mountWith('', { onScreenPad: true })
    expect(input.attributes('inputmode')).toBe('none')
  })

  it('marks the error and respects disabled', () => {
    // UI 11 · case 4 (field)
    const { input } = mountWith('', { error: true, disabled: true })
    expect(input.attributes('aria-invalid')).toBe('true')
    expect(input.attributes('disabled')).toBeDefined()
  })
})
