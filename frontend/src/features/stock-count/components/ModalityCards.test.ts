import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { BaseOptionCardGroup } from '@/shared/components'

import ModalityCards from './ModalityCards.vue'

describe('ModalityCards', () => {
  it('offers the two modalities as option cards and emits the choice (Stock-Count 14 · case 13)', async () => {
    const wrapper = mount(ModalityCards, { props: { modelValue: 'blind' } })

    const radios = wrapper.findAll('[role="radio"]')
    expect(radios.map((radio) => radio.text())).toEqual([
      'Contagem cegaQuem conta não vê saldo, custo nem diferença.',
      'Contagem abertaO saldo esperado aparece durante a contagem.',
    ])
    expect(wrapper.get('[role="radiogroup"]').attributes('aria-label')).toBe('Modalidade')
    expect(radios[0]!.attributes('aria-checked')).toBe('true')

    wrapper.getComponent(BaseOptionCardGroup).vm.$emit('update:modelValue', 'open')
    expect(wrapper.emitted('update:modelValue')).toEqual([['open']])
  })

  it('disables both cards: focusable and never chosen', () => {
    const wrapper = mount(ModalityCards, { props: { modelValue: 'blind', disabled: true } })

    expect(wrapper.findAll('[role="radio"]').every((radio) => radio.attributes('aria-disabled') === 'true')).toBe(true)
  })
})
