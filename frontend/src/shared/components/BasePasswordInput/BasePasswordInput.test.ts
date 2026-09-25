import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { nextTick, ref } from 'vue'

import BaseField from '../BaseField/BaseField.vue'
import BasePasswordInput from './BasePasswordInput.vue'

describe('BasePasswordInput', () => {
  it('toggles the password visibility', async () => {
    // case 14
    const wrapper = mount(BasePasswordInput, { attrs: { autocomplete: 'current-password' } })
    const input = wrapper.get('input')
    const toggle = wrapper.get('button')

    expect(input.attributes('type')).toBe('password')
    expect(toggle.attributes()).toMatchObject({
      'aria-pressed': 'false',
      'aria-label': 'Mostrar senha',
    })
    expect(toggle.attributes('aria-controls')).toBe(input.attributes('id'))
    expect(input.attributes('autocomplete')).toBe('current-password')

    await toggle.trigger('click')

    expect(input.attributes('type')).toBe('text')
    expect(toggle.attributes()).toMatchObject({
      'aria-pressed': 'true',
      'aria-label': 'Ocultar senha',
    })
  })

  it('never submits the form with the eye button', () => {
    // case 15
    const wrapper = mount(BasePasswordInput)

    expect(wrapper.get('button').attributes('type')).toBe('button')
  })

  it('exposes hide() to mask the password again', async () => {
    // case 16
    const wrapper = mount(BasePasswordInput)
    await wrapper.get('button').trigger('click')

    const exposed = wrapper.vm as unknown as { hide: () => void }
    exposed.hide()
    await nextTick()

    expect(wrapper.get('input').attributes('type')).toBe('password')
  })

  it('keeps v-model and the field context', async () => {
    const value = ref('')
    const wrapper = mount({
      components: { BaseField, BasePasswordInput },
      setup: () => ({ value }),
      template:
        '<BaseField label="Senha" error="Obrigatória."><BasePasswordInput v-model="value" /></BaseField>',
    })

    await wrapper.get('input').setValue('segredo')

    const inputId = wrapper.get('input').attributes('id')
    expect(value.value).toBe('segredo')
    expect(wrapper.get('label').attributes('for')).toBe(inputId)
    expect(wrapper.get('button').attributes('aria-controls')).toBe(inputId)
    expect(wrapper.get('input').attributes('aria-invalid')).toBe('true')
  })
})
