import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import BaseInput from '../BaseInput/BaseInput.vue'
import BaseField from './BaseField.vue'

function mountField(props: Record<string, unknown> = {}, slots: Record<string, string> = {}) {
  return mount(BaseField, {
    props: { label: 'E-mail', ...props },
    slots: { default: '<BaseInput />', ...slots },
    global: { components: { BaseInput } },
  })
}

function describedIds(wrapper: ReturnType<typeof mountField>): string[] {
  return (wrapper.get('input').attributes('aria-describedby') ?? '').split(' ').filter(Boolean)
}

describe('BaseField', () => {
  it('links the label to the input', () => {
    // case 05
    const wrapper = mountField()

    const input = wrapper.get('input')
    expect(wrapper.get('label').attributes('for')).toBe(input.attributes('id'))
    expect(wrapper.get('label').text()).toBe('E-mail')
  })

  it('describes the input with the hint', () => {
    // case 06
    const wrapper = mountField({ hint: 'Mínimo de 8 caracteres' })

    const hint = wrapper.get('[data-part="hint"]')
    expect(hint.text()).toBe('Mínimo de 8 caracteres')
    expect(describedIds(wrapper)).toContain(hint.attributes('id'))
  })

  it('marks the input invalid and describes it with the error', () => {
    // case 07
    const wrapper = mountField({ hint: 'Dica', error: 'E-mail obrigatório.' })

    const error = wrapper.get('[data-part="error"]')
    expect(error.text()).toBe('E-mail obrigatório.')
    expect(error.attributes('role')).toBeUndefined()
    expect(wrapper.get('input').attributes('aria-invalid')).toBe('true')
    expect(describedIds(wrapper)).toContain(error.attributes('id'))
  })

  it('is not invalid without an error', () => {
    const wrapper = mountField()

    expect(wrapper.get('input').attributes('aria-invalid')).toBeUndefined()
    expect(wrapper.find('[data-part="error"]').exists()).toBe(false)
  })

  it('renders the action slot in place of the hint', () => {
    // case 08
    const wrapper = mountField(
      { hint: 'Dica' },
      { action: '<a href="/suporte">Esqueci minha senha</a>' },
    )

    expect(wrapper.find('[data-part="hint"]').exists()).toBe(false)
    expect(wrapper.get('a').text()).toBe('Esqueci minha senha')
  })

  it('marks the input as required for screen readers', () => {
    const wrapper = mountField({ required: true })

    expect(wrapper.get('input').attributes('aria-required')).toBe('true')
  })

  it('generates different ids for two fields', () => {
    // case 09
    const wrapper = mount({
      components: { BaseField, BaseInput },
      template:
        '<div><BaseField label="A"><BaseInput /></BaseField><BaseField label="B"><BaseInput /></BaseField></div>',
    })

    const [first, second] = wrapper.findAll('input').map((input) => input.attributes('id'))
    expect(first).toBeTruthy()
    expect(first).not.toBe(second)
  })
})
