import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { nextTick, ref } from 'vue'

import BaseField from '../BaseField/BaseField.vue'
import BaseTextarea from './BaseTextarea.vue'

describe('BaseTextarea', () => {
  it('works with v-model in both directions', async () => {
    // case 01
    const value = ref('inicial')
    const wrapper = mount({
      components: { BaseTextarea },
      setup: () => ({ value }),
      template: '<BaseTextarea v-model="value" />',
    })

    await wrapper.get('textarea').setValue('digitado')
    expect(value.value).toBe('digitado')

    value.value = 'externo'
    await nextTick()
    expect((wrapper.get('textarea').element as HTMLTextAreaElement).value).toBe('externo')
  })

  it('takes id, description, invalid and required from the field', () => {
    // case 02
    const wrapper = mount(BaseField, {
      props: { label: 'Descrição', error: 'Texto longo demais.', required: true },
      slots: { default: '<BaseTextarea />' },
      global: { components: { BaseTextarea } },
    })

    const textarea = wrapper.get('textarea')
    expect(wrapper.get('label').attributes('for')).toBe(textarea.attributes('id'))
    expect(textarea.attributes('aria-describedby')).toBeTruthy()
    expect(textarea.attributes('aria-invalid')).toBe('true')
    expect(textarea.attributes('aria-required')).toBe('true')
  })

  it('forwards native attributes to the textarea and keeps class on the root', () => {
    // case 03
    const wrapper = mount(BaseTextarea, {
      attrs: { maxlength: '1000', placeholder: 'Detalhes adicionais', class: 'mt-4' },
    })

    expect(wrapper.get('textarea').attributes()).toMatchObject({ maxlength: '1000', placeholder: 'Detalhes adicionais' })
    expect(wrapper.element.getAttribute('maxlength')).toBeNull()
    expect(wrapper.classes()).toContain('mt-4')
  })

  it('shows the counter only with counter and maxlength', () => {
    // case 04
    const withMax = mount(BaseTextarea, {
      props: { counter: true, modelValue: 'Peso drenado' },
      attrs: { maxlength: 1000 },
    })
    const withoutMax = mount(BaseTextarea, { props: { counter: true, modelValue: 'Peso drenado' } })

    expect(withMax.text()).toContain('12/1000')
    expect(withoutMax.text()).not.toContain('/')
  })

  it('passes rows to the textarea, 3 by default', () => {
    // case 05
    expect(mount(BaseTextarea).get('textarea').attributes('rows')).toBe('3')
    expect(mount(BaseTextarea, { props: { rows: 5 } }).get('textarea').attributes('rows')).toBe('5')
  })

  it('disables the textarea', () => {
    // case 06
    expect(mount(BaseTextarea, { props: { disabled: true } }).get('textarea').attributes()).toHaveProperty('disabled')
  })
})
