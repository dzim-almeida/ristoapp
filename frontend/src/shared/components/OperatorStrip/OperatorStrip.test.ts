import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import OperatorStrip from './OperatorStrip.vue'

const OPTIONS = [
  { id: 'marcos', name: 'Marcos Silva' },
  { id: 'bruno', name: 'Bruno Costa', disabled: true, hint: 'bloqueado, 4:32' },
  { id: 'ana', name: 'Ana Lima' },
]

function names(wrapper: ReturnType<typeof mount>) {
  return wrapper.findAll('button[aria-pressed]')
}

describe('OperatorStrip', () => {
  it('emits the id of the clicked name', async () => {
    // UI 12 · case 1
    const wrapper = mount(OperatorStrip, { props: { options: OPTIONS } })
    await names(wrapper)[0]!.trigger('click')
    expect(wrapper.emitted('update:modelValue')).toEqual([['marcos']])
  })

  it('does not emit a disabled option, and shows why', async () => {
    // UI 12 · case 2
    const wrapper = mount(OperatorStrip, { props: { options: OPTIONS } })
    await names(wrapper)[1]!.trigger('click')
    expect(wrapper.emitted('update:modelValue')).toBeUndefined()
    expect(names(wrapper)[1]!.attributes('aria-disabled')).toBe('true')
    expect(names(wrapper)[1]!.text()).toContain('bloqueado, 4:32')
  })

  it('emits more from "Outros"', async () => {
    // UI 12 · case 3
    const wrapper = mount(OperatorStrip, { props: { options: OPTIONS } })
    await wrapper.findAll('button').find((button) => button.text() === 'Outros')!.trigger('click')
    expect(wrapper.emitted('more')).toHaveLength(1)
  })

  it('marks the chosen name with the received label, in the received order', () => {
    const wrapper = mount(OperatorStrip, { props: { options: OPTIONS, modelValue: 'ana', selectedLabel: 'abriu a OP' } })
    expect(names(wrapper).map((button) => button.attributes('aria-pressed'))).toEqual(['false', 'false', 'true'])
    expect(names(wrapper)[2]!.text()).toContain('abriu a OP')
    expect(names(wrapper).map((button) => button.text().split(/(?=[a-z]{2,}\b)/)[0])).toHaveLength(3)
  })

  it('shows at most three names', () => {
    const wrapper = mount(OperatorStrip, { props: { options: [...OPTIONS, { id: 'davi', name: 'Davi' }] } })
    expect(names(wrapper)).toHaveLength(3)
  })

  it('renders the empty slot without options', () => {
    // UI 12 · case 5 (strip)
    const wrapper = mount(OperatorStrip, { props: { options: [] }, slots: { empty: '<p>Nenhum cozinheiro com PIN.</p>' } })
    expect(wrapper.text()).toBe('Nenhum cozinheiro com PIN.')
    expect(wrapper.find('button').exists()).toBe(false)
  })
})
