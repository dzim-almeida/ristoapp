import { describe, expect, it } from 'vitest'

import { ITEM_ID } from '../fixtures'
import {
  movementFormDefaults,
  movementFormSchema,
  toCreateMovementPayload,
  type MovementFormValues,
} from './movement-form.schema'

const CONTEXT = { unit: 'kg' as const, stock: '45.500' }
const schema = movementFormSchema(() => CONTEXT)

const values = (overrides: Partial<MovementFormValues> = {}): MovementFormValues => ({
  ...movementFormDefaults(),
  itemId: ITEM_ID,
  unit: 'kg',
  quantity: '15',
  ...overrides,
})

function errors(input: MovementFormValues): Record<string, string> {
  const result = schema.safeParse(input)
  if (result.success) return {}
  return Object.fromEntries(result.error.issues.map((issue) => [String(issue.path[0]), issue.message]))
}

describe('movement form schema', () => {
  it('explains each invalid field', () => {
    // Transactions 06 · case 04
    expect(errors(values({ cost: null }))).toEqual({ cost: 'Informe o preço por unidade.' })
    expect(errors(values({ costMode: 'total', cost: null }))).toEqual({ cost: 'Informe o valor total.' })
    expect(errors(values({ movementType: 'production_use', quantity: '10' }))).toEqual({
      reason: 'Informe o motivo (mínimo de 3 caracteres).',
    })
    expect(errors(values({ movementType: 'production_use', quantity: '50', reason: 'Evento' }))).toEqual({
      quantity: 'Saldo insuficiente: disponível 45,5 kg',
    })
    expect(errors(values({ movementType: 'production_use', unit: 'g', quantity: '500.5', reason: 'Evento' }))).toEqual({
      quantity: 'Em g e ml, informe a quantidade sem casas decimais.',
    })
    expect(errors(values({ itemId: null, quantity: null, cost: '100' }))).toEqual({
      itemId: 'Escolha o insumo.',
      quantity: 'Informe a quantidade.',
    })
  })

  it('accepts an outgoing movement of the whole balance and in whole grams', () => {
    expect(errors(values({ movementType: 'waste', quantity: '45.5', reason: 'Validade' }))).toEqual({})
    expect(errors(values({ movementType: 'waste', unit: 'g', quantity: '500', reason: 'Validade' }))).toEqual({})
  })

  it('builds the bodies of Transactions 02 §4.1', () => {
    // Transactions 06 · case 05
    expect(toCreateMovementPayload(values({ cost: '100.00', reason: '  ', notes: '' }))).toEqual({
      movement_type: 'purchase',
      item_id: ITEM_ID,
      quantity: '15',
      unit: 'kg',
      cost: { unit_price: '100.00' },
    })
    expect(toCreateMovementPayload(values({ costMode: 'total', cost: '1500.00', reason: 'Fornecedor JB', notes: ' Pedido ' }))).toEqual({
      movement_type: 'purchase',
      item_id: ITEM_ID,
      quantity: '15',
      unit: 'kg',
      cost: { total_value: '1500.00' },
      reason: 'Fornecedor JB',
      notes: 'Pedido',
    })
    expect(toCreateMovementPayload(values({ movementType: 'waste', quantity: '2', reason: ' Validade vencida ' }))).toEqual({
      movement_type: 'waste',
      item_id: ITEM_ID,
      quantity: '2',
      unit: 'kg',
      reason: 'Validade vencida',
    })
    expect(
      toCreateMovementPayload(values({ movementType: 'stock_adjustment', direction: 'increase', quantity: '2', cost: '95.00', reason: 'Sobra' })),
    ).toEqual({
      movement_type: 'stock_adjustment',
      item_id: ITEM_ID,
      quantity: '2',
      unit: 'kg',
      direction: 'increase',
      unit_price: '95.00',
      reason: 'Sobra',
    })
    expect(
      toCreateMovementPayload(values({ movementType: 'stock_adjustment', direction: 'decrease', quantity: '1', cost: '95.00', reason: 'Falta' })),
    ).toEqual({
      movement_type: 'stock_adjustment',
      item_id: ITEM_ID,
      quantity: '1',
      unit: 'kg',
      direction: 'decrease',
      reason: 'Falta',
    })
  })
})
