import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { TYPE_TONES } from '../constants'
import type { MovementType } from '../types'
import MovementTypeBadge from './MovementTypeBadge.vue'

describe('MovementTypeBadge', () => {
  it.each<[MovementType, string]>([
    ['purchase', 'Entrada'],
    ['production_use', 'Saída'],
    ['waste', 'Perda'],
    ['stock_adjustment', 'Ajuste'],
    ['reversal', 'Estorno'],
    ['initial_balance', 'Saldo inicial'],
  ])('labels %s as %s', (type, label) => {
    // Transactions 05 · case 12
    const badge = mount(MovementTypeBadge, { props: { type } })

    expect(badge.text()).toBe(label)
    expect(badge.attributes('data-type')).toBe(type)
  })

  it('uses the tones of the spec', () => {
    expect(TYPE_TONES).toEqual({
      purchase: 'success',
      production_use: 'neutral',
      waste: 'danger',
      stock_adjustment: 'info',
      reversal: 'amber',
      initial_balance: 'brand',
      production_output: 'violet',
      sale_consumption: 'neutral',
    })
  })
})
