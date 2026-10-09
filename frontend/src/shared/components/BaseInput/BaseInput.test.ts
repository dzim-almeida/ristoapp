import { mount } from '@vue/test-utils'
import { Mail } from '@lucide/vue'
import { describe, expect, it } from 'vitest'
import { nextTick, ref } from 'vue'

import BaseInput from './BaseInput.vue'

describe('BaseInput', () => {
  it('works with v-model in both directions', async () => {
    // case 10
    const value = ref('inicial')
    const wrapper = mount({
      components: { BaseInput },
      setup: () => ({ value }),
      template: '<BaseInput v-model="value" />',
    })

    await wrapper.get('input').setValue('digitado')
    expect(value.value).toBe('digitado')

    value.value = 'externo'
    await nextTick()
    expect((wrapper.get('input').element as HTMLInputElement).value).toBe('externo')
  })

  it('clears a search with its own button and hides the native one', async () => {
    // UI-01 revision 8: the blue X of the browser left; ours follows the design
    const value = ref('')
    const wrapper = mount(
      {
        components: { BaseInput },
        setup: () => ({ value }),
        template: '<BaseInput v-model="value" type="search" clearable clear-label="Limpar busca" />',
      },
      { attachTo: document.body },
    )
    const input = wrapper.get('input')
    expect(input.classes()).toContain('[&::-webkit-search-cancel-button]:appearance-none')
    // Nothing to clear yet
    expect(wrapper.find('button[aria-label="Limpar busca"]').exists()).toBe(false)

    value.value = 'azeitona'
    await nextTick()
    const clear = wrapper.get('button[aria-label="Limpar busca"]')
    expect(clear.attributes('type')).toBe('button')
    await clear.trigger('click')

    expect(value.value).toBe('')
    expect(wrapper.findComponent(BaseInput).emitted('clear')).toHaveLength(1)
    expect(document.activeElement).toBe(input.element)
    wrapper.unmount()
  })

  it('forwards native attributes to the input, not to the wrapper', () => {
    // case 11
    const wrapper = mount(BaseInput, {
      attrs: {
        autocomplete: 'email',
        inputmode: 'email',
        name: 'email',
        placeholder: 'nome@exemplo.com',
      },
    })

    expect(wrapper.get('input').attributes()).toMatchObject({
      autocomplete: 'email',
      inputmode: 'email',
      name: 'email',
      placeholder: 'nome@exemplo.com',
    })
    expect(wrapper.element.getAttribute('autocomplete')).toBeNull()
  })

  it('applies the mask to the input', async () => {
    // case 12
    const value = ref('')
    const wrapper = mount({
      components: { BaseInput },
      setup: () => ({ value }),
      template: '<BaseInput v-model="value" mask="(##) #####-####" />',
    })

    await wrapper.get('input').setValue('11987654321')

    expect((wrapper.get('input').element as HTMLInputElement).value).toBe('(11) 98765-4321')
    expect(value.value).toBe('(11) 98765-4321')
  })

  it('works outside a BaseField', () => {
    // case 13
    const wrapper = mount(BaseInput, { props: { invalid: true } })

    expect(wrapper.get('input').attributes('aria-invalid')).toBe('true')
    expect(wrapper.get('input').attributes('id')).toBeUndefined()
  })

  it('types text in 16 px and hides the decorative icon', () => {
    const wrapper = mount(BaseInput, { props: { leadingIcon: Mail } })

    expect(wrapper.get('input').classes()).toContain('text-base')
    expect(wrapper.get('svg').attributes('aria-hidden')).toBe('true')
  })

  it('uses a monospace font on demand', () => {
    const wrapper = mount(BaseInput, { props: { monospace: true } })

    expect(wrapper.get('input').classes()).toContain('font-mono')
  })

  it('passes native type, disabled and readonly', () => {
    const wrapper = mount(BaseInput, { props: { type: 'email', disabled: true, readonly: true } })

    const input = wrapper.get('input')
    expect(input.attributes('type')).toBe('email')
    expect(input.attributes()).toHaveProperty('disabled')
    expect(input.attributes()).toHaveProperty('readonly')
  })

  it('keeps the typed text clear of what sits at the right', () => {
    // An icon takes 48 px; a badge ("Filtro ativo") needs the wide space
    const icon = mount(BaseInput, { slots: { trailing: '<button>ver</button>' } })
    const badge = mount(BaseInput, { props: { trailingSpace: 'wide' }, slots: { trailing: '<span>Filtro ativo</span>' } })
    const empty = mount(BaseInput, { props: { trailingSpace: 'wide' } })

    expect(icon.get('input').classes()).toContain('pr-12')
    expect(badge.get('input').classes()).toContain('pr-28')
    expect(empty.get('input').classes()).toContain('pr-3.5')
  })

  it('aligns the text to the end with align="end" (UI-05)', () => {
    expect(mount(BaseInput, { props: { align: 'end' } }).get('input').classes()).toContain('text-right')
    expect(mount(BaseInput).get('input').classes()).not.toContain('text-right')
  })
})
