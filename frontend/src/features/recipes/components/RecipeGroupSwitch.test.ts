import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import RecipeGroupSwitch from './RecipeGroupSwitch.vue'

const labels = (wrapper: ReturnType<typeof mount>) => wrapper.findAll('[role="radio"]').map((tab) => tab.text())

describe('RecipeGroupSwitch', () => {
  it('shows Pratos and Produção by name alone, and marks the chosen one', () => {
    const wrapper = mount(RecipeGroupSwitch, { props: { modelValue: 'dish' } })

    expect(labels(wrapper)).toEqual(['Pratos', 'Produção'])
    expect(wrapper.get('[role="radio"][aria-checked="true"]').text()).toBe('Pratos')
    expect(wrapper.get('[role="radiogroup"]').attributes('aria-label') ?? wrapper.text()).toBeTruthy()
  })

  it('is as wide as its options, not the row it sits in', () => {
    const wrapper = mount(RecipeGroupSwitch, { props: { modelValue: 'dish' } })

    expect(wrapper.get('[role="radiogroup"]').classes()).toContain('self-start')
  })

  it('emits the group chosen by click', async () => {
    const wrapper = mount(RecipeGroupSwitch, { props: { modelValue: 'dish' } })

    await wrapper.findAll('[role="radio"]')[1]!.trigger('click')

    expect(wrapper.emitted('update:modelValue')).toEqual([['production']])
  })
})
