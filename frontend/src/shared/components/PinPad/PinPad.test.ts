import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import PinPad from './PinPad.vue'

function key(wrapper: ReturnType<typeof mount>, name: string) {
  return wrapper.findAll('button').find((button) => (button.attributes('aria-label') ?? button.text()) === name)!
}

describe('PinPad', () => {
  it('emits digit, clear and backspace', async () => {
    // UI 11 · case 3
    const wrapper = mount(PinPad)
    await key(wrapper, '7').trigger('click')
    await key(wrapper, '0').trigger('click')
    await key(wrapper, 'Limpar').trigger('click')
    await key(wrapper, 'Apagar').trigger('click')

    expect(wrapper.emitted('digit')).toEqual([['7'], ['0']])
    expect(wrapper.emitted('clear')).toHaveLength(1)
    expect(wrapper.emitted('backspace')).toHaveLength(1)
  })

  it('has twelve named keys', () => {
    const wrapper = mount(PinPad)
    expect(wrapper.findAll('button')).toHaveLength(12)
    expect(wrapper.get('[role="group"]').attributes('aria-label')).toBe('Teclado numérico')
  })

  it('emits nothing when disabled', async () => {
    // UI 11 · case 4 (pad)
    const wrapper = mount(PinPad, { props: { disabled: true } })
    for (const button of wrapper.findAll('button')) {
      expect(button.attributes('disabled')).toBeDefined()
      await button.trigger('click')
    }
    expect(wrapper.emitted()).not.toHaveProperty('digit')
  })
})
