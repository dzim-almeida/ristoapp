import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { BaseSegmentedControl, BaseSelect } from '@/shared/components'

import { CARLA, RESPONSIBLES } from '../fixtures'
import CountSettingsFields from './CountSettingsFields.vue'

const SELF = { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza' }
const mountFields = (locked: boolean) =>
  mount(CountSettingsFields, {
    props: { responsibles: RESPONSIBLES, locked, self: SELF, responsibleId: CARLA.id, modality: 'open', instructions: '' },
  })

describe('CountSettingsFields', () => {
  it('lets the admin choose; locks the stockist to themselves and blind', () => {
    // Stock-Count 09 · case 35
    const admin = mountFields(false)
    expect(admin.getComponent(BaseSelect).props('disabled')).toBe(false)
    expect(admin.getComponent(BaseSelect).props('options')).toHaveLength(3)
    expect(admin.getComponent(BaseSegmentedControl).props('modelValue')).toBe('open')

    const stockist = mountFields(true)
    expect(stockist.getComponent(BaseSelect).props('disabled')).toBe(true)
    expect(stockist.getComponent(BaseSelect).props('modelValue')).toBe(SELF.id)
    expect(stockist.getComponent(BaseSegmentedControl).props()).toMatchObject({ disabled: true, modelValue: 'blind' })
    expect(stockist.text()).toContain('Só o admin escolhe. O estoquista cria a contagem para si.')
  })
})
