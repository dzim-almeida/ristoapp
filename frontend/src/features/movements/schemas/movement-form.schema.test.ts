import { describe, expect, it } from 'vitest'

import { BOX, ITEM_ID, OLD_BUNDLE } from '../fixtures'
import {
  movementFormDefaults,
  movementFormSchema,
  toCreateMovementPayload,
  type MovementFormValues,
} from './movement-form.schema'

const JAR = { ...BOX, id: '9f0a1b2c-3d4e-4f5a-8b6c-7d8e9f0a1b2c', name: 'Pote', factor: '333.3333' }
const CONTEXT = {
  unit: 'kg' as const,
  stock: '45.500',
  baseUnit: 'g' as const,
  packages: [BOX, OLD_BUNDLE, JAR],
  reserved: '0.000',
  free: '45.500',
}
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

  it('limits a Saída to the free stock, after the physical balance', () => {
    // Transactions 12 · cases 07 and 08: 50 kg, 45 kg reserved, 5 kg free
    const reserved = movementFormSchema(() => ({ ...CONTEXT, stock: '50.000', reserved: '45.000', free: '5.000' }))
    const issues = (input: MovementFormValues) => {
      const result = reserved.safeParse(input)
      return result.success ? {} : Object.fromEntries(result.error.issues.map((issue) => [String(issue.path[0]), issue.message]))
    }

    expect(issues(values({ movementType: 'production_use', quantity: '6', reason: 'Evento' }))).toEqual({
      quantity: 'Saldo livre insuficiente: livre 5 kg (45 kg reservados para produção)',
    })
    expect(issues(values({ movementType: 'production_use', quantity: '60', reason: 'Evento' }))).toEqual({
      quantity: 'Saldo insuficiente: disponível 50 kg',
    })
    expect(issues(values({ movementType: 'production_use', quantity: '5', reason: 'Evento' }))).toEqual({})
    expect(issues(values({ movementType: 'waste', quantity: '10', reason: 'Validade' }))).toEqual({})
  })

  it('explains the separated and the expired stock of a semi-prepared item, in the order of the API', () => {
    // Final verification V7: 3,5 kg in stock, 0,5 kg separated, 1 kg expired stored, no reservation, 2 kg free
    const semi = movementFormSchema(() => ({ ...CONTEXT, stock: '3.500', separated: '0.500', expired: '1.000', free: '2.000' }))
    const issues = (input: MovementFormValues) => {
      const result = semi.safeParse(input)
      return result.success ? {} : Object.fromEntries(result.error.issues.map((issue) => [String(issue.path[0]), issue.message]))
    }

    const separated = { quantity: '0,5 kg separados. Devolva ou registre a perda na tela de Separação.' }
    expect(issues(values({ movementType: 'production_use', quantity: '3.5', reason: 'Evento' }))).toEqual(separated)
    expect(issues(values({ movementType: 'waste', quantity: '3.2', reason: 'Validade' }))).toEqual(separated)
    expect(issues(values({ movementType: 'stock_adjustment', direction: 'decrease', quantity: '3.2', reason: 'Balanço' }))).toEqual(separated)
    expect(issues(values({ movementType: 'production_use', quantity: '2.5', reason: 'Evento' }))).toEqual({
      quantity: 'Só 2 kg válido. 1 kg está vencido: descarte antes de usar.',
    })
    // Perda and Ajuste take the expired too (decision 70)
    expect(issues(values({ movementType: 'waste', quantity: '3', reason: 'Validade' }))).toEqual({})
    expect(issues(values({ movementType: 'production_use', quantity: '2', reason: 'Evento' }))).toEqual({})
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

  it('checks an entry by package (Transactions 09)', () => {
    // Transactions 09 · case 04
    const byPackage = (overrides: Partial<MovementFormValues>) =>
      values({ unit: null, packageId: BOX.id, cost: '1080', ...overrides })
    expect(errors(byPackage({ quantity: '1.5' }))).toEqual({
      quantity: 'Informe a quantidade de embalagens sem casas decimais.',
    })
    expect(errors(byPackage({ packageId: JAR.id, quantity: '3' }))).toEqual({
      quantity: 'Com esta embalagem, a quantidade não fecha num valor exato do estoque. Lance pela unidade.',
    })
    expect(errors(byPackage({ packageId: OLD_BUNDLE.id, quantity: '1' }))).toEqual({
      packageId: 'Escolha a unidade ou a embalagem.',
    })
    expect(errors(byPackage({ packageId: null, quantity: '1' }))).toEqual({ unit: 'Escolha a unidade ou a embalagem.' })
    expect(errors(byPackage({ quantity: '2' }))).toEqual({})
  })

  it('sends package_id or unit, never both (Transactions 09)', () => {
    // Transactions 09 · case 05
    const purchase = toCreateMovementPayload(values({ unit: null, packageId: BOX.id, quantity: '2', cost: '1080' }))
    const outgoing = toCreateMovementPayload(values({ movementType: 'production_use', quantity: '10', reason: 'Evento' }))
    expect(purchase).toMatchObject({ movement_type: 'purchase', package_id: BOX.id, quantity: '2' })
    expect(purchase).not.toHaveProperty('unit')
    expect(outgoing).toMatchObject({ unit: 'kg' })
    expect(outgoing).not.toHaveProperty('package_id')
  })
})
