import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import CountKindCards from './CountKindCards.vue'

const radio = (wrapper: ReturnType<typeof mount>, text: string) =>
  wrapper.findAll('[role="radio"]').find((node) => node.text().includes(text))!

describe('CountKindCards', () => {
  it('offers "Completa" and "Parcial" and emits the one clicked', async () => {
    // Stock-Count 37 · case 01
    const wrapper = mount(CountKindCards, { props: { modelValue: 'complete' } })

    expect(wrapper.findAll('[role="radio"]').map((node) => node.text())[0]).toContain('Completa')
    expect(wrapper.text()).toContain('Fecha o ciclo do CMV.')
    expect(wrapper.text()).toContain('Atualiza o estoque, mas não fecha o ciclo.')
    await radio(wrapper, 'Parcial').trigger('click')
    expect(wrapper.emitted('update:modelValue')?.[0]).toEqual(['partial'])

    await wrapper.setProps({ modelValue: 'partial' })
    await radio(wrapper, 'Completa').trigger('click')
    expect(wrapper.emitted('update:modelValue')?.[1]).toEqual(['complete'])
  })

  it('chooses nothing while disabled', async () => {
    const wrapper = mount(CountKindCards, { props: { modelValue: 'complete', disabled: true } })

    await radio(wrapper, 'Parcial').trigger('click')

    expect(wrapper.emitted('update:modelValue')).toBeUndefined()
  })
})
