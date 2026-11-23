import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { ref } from 'vue'

import BaseCheckbox from './BaseCheckbox.vue'

let mounted: { unmount: () => void } | null = null

afterEach(() => {
  mounted?.unmount()
  mounted = null
})

function mountWithModel(initial = false, props: Record<string, unknown> = {}) {
  const value = ref(initial)
  // Attached to the document: jsdom only forwards a label click to its control
  // when the elements are connected, like in a real page
  const wrapper = mount({
    components: { BaseCheckbox },
    setup: () => ({ value, props }),
    template:
      '<BaseCheckbox v-model="value" v-bind="props">Lembrar de mim <a href="#termos">Termos</a></BaseCheckbox>',
  }, { attachTo: document.body })
  mounted = wrapper
  return { wrapper, value }
}

describe('BaseCheckbox', () => {
  it('toggles the model when the label is clicked', async () => {
    // case 17
    const { wrapper, value } = mountWithModel()

    await wrapper.get('label').trigger('click')
    expect(value.value).toBe(true)

    await wrapper.get('label').trigger('click')
    expect(value.value).toBe(false)
  })

  it('is a native, focusable checkbox that toggles on change (space key in a browser)', async () => {
    // case 18
    const { wrapper, value } = mountWithModel()
    const input = wrapper.get('input')

    expect(input.attributes('type')).toBe('checkbox')
    expect(input.attributes('tabindex')).toBeUndefined()
    await input.setValue(true)

    expect(value.value).toBe(true)
  })

  it('links the error message to the checkbox', () => {
    // case 19
    const { wrapper } = mountWithModel(false, { error: 'Aceite os termos para continuar.' })

    const input = wrapper.get('input')
    const error = wrapper.get('[data-part="error"]')
    expect(error.text()).toBe('Aceite os termos para continuar.')
    expect(input.attributes('aria-invalid')).toBe('true')
    expect(input.attributes('aria-describedby')).toBe(error.attributes('id'))
  })

  it('has a 44 px tall clickable area', () => {
    const { wrapper } = mountWithModel()

    expect(wrapper.get('label').classes()).toContain('min-h-11')
  })

  it('does not toggle when a link inside the label is clicked', async () => {
    const { wrapper, value } = mountWithModel()

    await wrapper.get('a').trigger('click')

    expect(value.value).toBe(false)
  })

  it('can be disabled', () => {
    const { wrapper } = mountWithModel(false, { disabled: true })

    expect(wrapper.get('input').attributes()).toHaveProperty('disabled')
  })

  it('links the hint to the checkbox, before the error', () => {
    // Sales review: the hint of "Item de revenda" was not read with the box (Inventory 25)
    const { wrapper } = mountWithModel(false, { hint: 'Vendido como vem.', error: 'Não permitido.' })

    const input = wrapper.get('input')
    const hint = wrapper.get('[data-part="hint"]')
    expect(hint.text()).toBe('Vendido como vem.')
    expect(input.attributes('aria-describedby')).toBe(`${hint.attributes('id')} ${wrapper.get('[data-part="error"]').attributes('id')}`)
  })

  it('has no hint without the prop', () => {
    const { wrapper } = mountWithModel()
    expect(wrapper.find('[data-part="hint"]').exists()).toBe(false)
    expect(wrapper.get('input').attributes('aria-describedby')).toBeUndefined()
  })
})
