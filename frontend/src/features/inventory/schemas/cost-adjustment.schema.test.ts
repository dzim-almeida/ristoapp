import { describe, expect, it } from 'vitest'

import { parseCostAdjustment } from './cost-adjustment.schema'

const COST = 'Informe um custo maior que zero.'
const REASON = 'Informe o motivo (de 3 a 200 caracteres).'

describe('cost adjustment form (Inventory 61 §5)', () => {
  it.each([
    [null, COST],
    ['0', COST],
    ['0.0000', COST],
    ['100000', 'O custo pode ir até R$ 99.999,9999.'],
  ])('1: cost %s is refused', (unitCost, message) => {
    expect(parseCostAdjustment({ unitCost, reason: 'Erro na nota' }, 'kg')).toEqual({ errors: { unitCost: message } })
  })

  it.each(['ab', '  ab  ', 'a'.repeat(201)])('1: reason "%s" is refused', (reason) => {
    expect(parseCostAdjustment({ unitCost: '40', reason }, 'kg')).toEqual({ errors: { reason: REASON } })
  })

  it('2: the body carries the cost as text and the trimmed reason', () => {
    expect(parseCostAdjustment({ unitCost: '40.0000', reason: '  Erro na nota  ' }, 'kg')).toEqual({
      payload: { unit_cost: '40.0000', unit: 'kg', reason: 'Erro na nota' },
    })
    expect(parseCostAdjustment({ unitCost: '99999.9999', reason: 'a'.repeat(200) }, 'kg')).toHaveProperty('payload')
  })
})
