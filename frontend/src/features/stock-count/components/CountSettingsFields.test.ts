import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { BaseSelect } from '@/shared/components'

import { CARLA, RESPONSIBLES } from '../test-support/fixtures'
import CountSettingsFields from './CountSettingsFields.vue'
import ModalityCards from './ModalityCards.vue'

const SELF = { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza' }
const mountFields = (locked: boolean) =>
  mount(CountSettingsFields, {
    props: { responsibles: RESPONSIBLES.filter((person) => person.role !== 'cook'), locked, self: SELF, responsibleId: CARLA.id, modality: 'open', instructions: '' },
  })

describe('CountSettingsFields', () => {
  it('lets the admin choose; locks the stockist to themselves and blind', () => {
    // Stock-Count 09 · case 35
    const admin = mountFields(false)
    expect(admin.getComponent(BaseSelect).props('disabled')).toBe(false)
    expect(admin.getComponent(BaseSelect).props('options')).toHaveLength(3)
    // Stock-Count 14 · case 14: the modality in option cards
    expect(admin.getComponent(ModalityCards).props()).toMatchObject({ modelValue: 'open', disabled: false })
    expect(admin.findAll('[role="radio"]')).toHaveLength(2)

    const stockist = mountFields(true)
    expect(stockist.getComponent(BaseSelect).props('disabled')).toBe(true)
    expect(stockist.getComponent(BaseSelect).props('modelValue')).toBe(SELF.id)
    expect(stockist.getComponent(ModalityCards).props()).toMatchObject({ disabled: true, modelValue: 'blind' })
    // Stock-Count 55 · §8.6
    expect(admin.get('[data-part="responsible-help"]').text()).toBe('Inicia a contagem e fica com os grupos sem outro responsável. O cozinheiro só pode ser responsável por grupo.')
    expect(stockist.get('[data-part="responsible-help"]').text()).toBe('O estoquista cria a contagem para si.')
  })
})
