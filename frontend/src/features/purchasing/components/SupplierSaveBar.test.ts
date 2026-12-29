import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import SupplierSaveBar from './SupplierSaveBar.vue'

const button = (wrapper: ReturnType<typeof mount>, text: string) =>
  wrapper.findAll('button').find((b) => b.text() === text)!

describe('SupplierSaveBar (Purchasing 03 §9.3)', () => {
  it('shows "Nenhuma alteração para salvar" and disables both buttons when clean', () => {
    // case 18
    const wrapper = mount(SupplierSaveBar, { props: { changeCount: 0 } })

    expect(wrapper.text()).toContain('Nenhuma alteração para salvar')
    expect(button(wrapper, 'Descartar alterações').attributes('disabled')).toBeDefined()
    expect(button(wrapper, 'Salvar alterações').attributes('disabled')).toBeDefined()
  })

  it('counts the pending changes and emits discard and save from the active buttons', async () => {
    // case 19
    const one = mount(SupplierSaveBar, { props: { changeCount: 1 } })
    expect(one.text()).toContain('1 alteração pendente')
    const three = mount(SupplierSaveBar, { props: { changeCount: 3 } })
    expect(three.text()).toContain('3 alterações pendentes')

    await button(three, 'Descartar alterações').trigger('click')
    await button(three, 'Salvar alterações').trigger('click')

    expect(three.emitted('discard')).toHaveLength(1)
    expect(three.emitted('save')).toHaveLength(1)
  })

  it('disables both buttons and shows loading on save while saving', () => {
    // case 20
    const wrapper = mount(SupplierSaveBar, { props: { changeCount: 2, saving: true } })

    expect(wrapper.text()).toContain('2 alterações pendentes')
    const buttons = wrapper.findAll('button')
    expect(buttons).toHaveLength(2)
    expect(buttons.every((b) => b.attributes('disabled') !== undefined)).toBe(true)
    expect(buttons[1]!.attributes('aria-busy')).toBe('true')
  })
})
