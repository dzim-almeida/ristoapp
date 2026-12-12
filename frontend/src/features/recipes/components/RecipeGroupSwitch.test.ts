import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import RecipeGroupSwitch from './RecipeGroupSwitch.vue'

const labels = (wrapper: ReturnType<typeof mount>) => wrapper.findAll('[role="radio"]').map((tab) => tab.text())

describe('RecipeGroupSwitch', () => {
  it('shows Pratos and Produção with the counts, and marks the chosen one', () => {
    const wrapper = mount(RecipeGroupSwitch, { props: { modelValue: 'dish', counts: { dish: '38', production: '12' } } })

    expect(labels(wrapper)).toEqual(['Pratos 38', 'Produção 12'])
    expect(wrapper.get('[role="radio"][aria-checked="true"]').text()).toBe('Pratos 38')
    expect(wrapper.get('[role="radiogroup"]').attributes('aria-label') ?? wrapper.text()).toBeTruthy()
  })

  it('shows the names alone while the counts load', () => {
    const wrapper = mount(RecipeGroupSwitch, { props: { modelValue: 'dish', counts: null } })

    expect(labels(wrapper)).toEqual(['Pratos', 'Produção'])
  })

  it('shows the "N de 15" text it is given', () => {
    const wrapper = mount(RecipeGroupSwitch, { props: { modelValue: 'production', counts: { dish: '15 de 15', production: '2 de 15' } } })

    expect(labels(wrapper)).toEqual(['Pratos 15 de 15', 'Produção 2 de 15'])
    expect(wrapper.get('[role="radio"][aria-checked="true"]').text()).toBe('Produção 2 de 15')
  })

  it('emits the group chosen by click', async () => {
    const wrapper = mount(RecipeGroupSwitch, { props: { modelValue: 'dish' } })

    await wrapper.findAll('[role="radio"]')[1]!.trigger('click')

    expect(wrapper.emitted('update:modelValue')).toEqual([['production']])
  })
})
