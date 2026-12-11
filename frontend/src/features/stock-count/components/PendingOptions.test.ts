import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import PendingOptions, { type PendingOption } from './PendingOptions.vue'

const OPTIONS: PendingOption[] = [
  { value: 'a', title: 'Entrada na sobra', description: 'Lança a sobra como entrada.' },
  { value: 'b', title: 'Manter o estoque atual', description: 'Não lança nada.', suggested: true },
]

const mountOptions = (value: string | null = null) =>
  mount(PendingOptions, { props: { options: OPTIONS, modelValue: value, 'onUpdate:modelValue': () => undefined } })

describe('PendingOptions', () => {
  it('lists the options as radios with the suggested tag inside the option, none chosen at first (pending item 5)', () => {
    const wrapper = mountOptions()
    const radios = wrapper.findAll('[role="radio"]')
    expect(radios.map((radio) => radio.attributes('aria-checked'))).toEqual(['false', 'false'])
    expect(radios[1]!.get('[data-part="suggested"]').text()).toBe('Sugerida')
    expect(radios[0]!.find('[data-part="suggested"]').exists()).toBe(false)
    expect(wrapper.text()).toContain('Como resolver')
  })

  it('chooses on click and with the arrow keys, and marks the chosen one with the red border', async () => {
    const wrapper = mount(PendingOptions, { props: { options: OPTIONS, modelValue: null } , attachTo: document.body })
    await wrapper.findAll('[role="radio"]')[0]!.trigger('click')
    expect(wrapper.emitted('update:modelValue')![0]).toEqual(['a'])
    await wrapper.setProps({ modelValue: 'a' })
    expect(wrapper.findAll('[role="radio"]')[0]!.classes()).toContain('border-primary')
    await wrapper.findAll('[role="radio"]')[0]!.trigger('keydown', { key: 'ArrowDown' })
    expect(wrapper.emitted('update:modelValue')!.at(-1)).toEqual(['b'])
    wrapper.unmount()
  })
})
