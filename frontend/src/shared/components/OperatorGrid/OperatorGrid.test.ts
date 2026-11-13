import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import OperatorGrid from './OperatorGrid.vue'

const OPTIONS = [
  { id: 'julia', name: 'Júlia Prado' },
  { id: 'marcos', name: 'Marcos Silva' },
  { id: 'juca', name: 'Juca Dias' },
  { id: 'bruno', name: 'Bruno Costa', disabled: true, hint: 'bloqueado, 12:00' },
]

function options(wrapper: ReturnType<typeof mount>) {
  return wrapper.findAll('[role="option"]')
}

describe('OperatorGrid', () => {
  it('filters by the search keeping the received order, and counts', async () => {
    // UI 12 · case 4
    const wrapper = mount(OperatorGrid, { props: { options: OPTIONS } })
    expect(wrapper.text()).toContain('Mostrando 4 de 4')

    await wrapper.get('input').setValue('ju')

    expect(options(wrapper).map((option) => option.get('.font-semibold').text())).toEqual(['Júlia Prado', 'Juca Dias'])
    expect(wrapper.text()).toContain('Mostrando 2 de 4')
  })

  it('emits the chosen id, never a disabled one', async () => {
    const wrapper = mount(OperatorGrid, { props: { options: OPTIONS } })
    await options(wrapper)[1]!.trigger('click')
    await options(wrapper)[3]!.trigger('click')
    expect(wrapper.emitted('update:modelValue')).toEqual([['marcos']])
  })

  it('walks the listbox with the arrow keys and chooses with Enter', async () => {
    const wrapper = mount(OperatorGrid, { props: { options: OPTIONS }, attachTo: document.body })
    await options(wrapper)[0]!.trigger('keydown', { key: 'ArrowDown' })
    await new Promise((resolve) => setTimeout(resolve, 0))
    expect(document.activeElement).toBe(options(wrapper)[1]!.element)
    expect(options(wrapper).map((option) => option.attributes('tabindex'))).toEqual(['-1', '0', '-1', '-1'])

    await options(wrapper)[1]!.trigger('keydown', { key: 'Enter' })
    expect(wrapper.emitted('update:modelValue')).toEqual([['marcos']])
    wrapper.unmount()
  })

  it('marks the selection and emits back', async () => {
    const wrapper = mount(OperatorGrid, { props: { options: OPTIONS, modelValue: 'juca' } })
    expect(options(wrapper)[2]!.attributes('aria-selected')).toBe('true')
    await wrapper.findAll('button').find((button) => button.text() === 'Voltar')!.trigger('click')
    expect(wrapper.emitted('back')).toHaveLength(1)
  })

  it('renders the empty slot without options', () => {
    // UI 12 · case 5
    const wrapper = mount(OperatorGrid, { props: { options: [] }, slots: { empty: '<p>Nenhum cozinheiro com PIN.</p>' } })
    expect(wrapper.text()).toContain('Nenhum cozinheiro com PIN.')
    expect(wrapper.find('[role="listbox"]').exists()).toBe(false)
  })
})
