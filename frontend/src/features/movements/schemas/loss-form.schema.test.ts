import { describe, expect, it } from 'vitest'

import { ITEM_ID } from '../fixtures'
import { LOSS_FUTURE } from '../constants'
import { lossFormDefaults, toDeclareLossPayload, toUpdateLossPayload, validateLossForm, type LossFormValues } from './loss-form.schema'

const NOW = new Date(2026, 11, 3, 14, 20)
const values = (overrides: Partial<LossFormValues> = {}): LossFormValues => ({
  ...lossFormDefaults(NOW),
  itemId: ITEM_ID,
  quantity: '2.000',
  unit: 'kg',
  cause: 'spoiled',
  ...overrides,
})

describe('loss form (Transactions 20 · case 12)', () => {
  it('starts at now, with nothing chosen', () => {
    expect(lossFormDefaults(NOW)).toEqual({ itemId: null, quantity: null, unit: null, cause: null, date: '03/12/2026', time: '14:20' })
  })

  it('explains each invalid field', () => {
    expect(validateLossForm(values(), NOW)).toEqual({})
    expect(validateLossForm(lossFormDefaults(NOW), NOW)).toEqual({
      itemId: 'Escolha o insumo.',
      unit: 'Escolha a unidade.',
      quantity: 'Informe a quantidade perdida.',
      cause: 'Escolha a causa.',
    })
    expect(validateLossForm(values({ quantity: '0' }), NOW).quantity).toBe('Informe a quantidade perdida.')
    expect(validateLossForm(values({ unit: 'g', quantity: '0.5' }), NOW).quantity).toBe(
      'Em g e ml, informe a quantidade sem casas decimais.',
    )
    expect(validateLossForm(values({ unit: 'g', quantity: '500' }), NOW)).toEqual({})
  })

  it('refuses a loss in the future or without a real date (case 14, IN_FUTURE before sending)', () => {
    expect(validateLossForm(values({ time: '14:21' }), NOW)).toEqual({ when: LOSS_FUTURE })
    expect(validateLossForm(values({ date: '31/11/2026' }), NOW)).toEqual({ when: 'Informe a data e a hora da perda.' })
    expect(validateLossForm(values({ date: '02/12/2026', time: '09:00' }), NOW)).toEqual({})
  })

  it('builds the bodies: the quantity as text, the unit, the cause and the instant', () => {
    const occurredAt = new Date(2026, 11, 2, 9, 0).toISOString()
    const typed = values({ quantity: '1.500', date: '02/12/2026', time: '09:00' })

    expect(toDeclareLossPayload(typed)).toEqual({
      item_id: ITEM_ID,
      quantity: '1.500',
      unit: 'kg',
      cause: 'spoiled',
      occurred_at: occurredAt,
    })
    // The item never changes on a correction
    expect(toUpdateLossPayload(typed)).toEqual({ quantity: '1.500', unit: 'kg', cause: 'spoiled', occurred_at: occurredAt })
  })
})
