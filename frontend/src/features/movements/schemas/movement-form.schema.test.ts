import { describe, expect, it } from 'vitest'

import { BOX, ITEM_ID, OLD_BUNDLE, SUPPLIER_ID } from '../fixtures'
import {
  localDateTime,
  movementFormDefaults,
  movementFormSchema,
  RECEIVED_AT_IN_FUTURE,
  toCreateMovementPayload,
  toInstant,
  type MovementFormValues,
} from './movement-form.schema'

const JAR = { ...BOX, id: '9f0a1b2c-3d4e-4f5a-8b6c-7d8e9f0a1b2c', name: 'Pote', factor: '333.3333' }
const CONTEXT = {
  unit: 'kg' as const,
  stock: '45.500',
  baseUnit: 'g' as const,
  packages: [BOX, OLD_BUNDLE, JAR],
}
const schema = movementFormSchema(() => CONTEXT)

const values = (overrides: Partial<MovementFormValues> = {}): MovementFormValues => ({
  ...movementFormDefaults(),
  itemId: ITEM_ID,
  unit: 'kg',
  quantity: '15',
  cost: '100.00',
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
    expect(errors(values({ unit: 'g', quantity: '500.5' }))).toEqual({
      quantity: 'Em g e ml, informe a quantidade sem casas decimais.',
    })
    expect(errors(values({ itemId: null, quantity: null }))).toEqual({
      itemId: 'Escolha o insumo.',
      quantity: 'Informe a quantidade.',
    })
    // The reason is optional on an Entrada
    expect(errors(values({ reason: '' }))).toEqual({})
  })

  it('checks the receipt: a real date and time, not in the future (Transactions 20 · case 02)', () => {
    const now = new Date(2026, 11, 3, 14, 20)
    const at = movementFormSchema(() => CONTEXT, () => now)
    const issues = (input: MovementFormValues) => {
      const result = at.safeParse(input)
      return result.success ? {} : Object.fromEntries(result.error.issues.map((issue) => [String(issue.path[0]), issue.message]))
    }

    expect(issues(values({ receivedDate: '03/12/2026', receivedTime: '14:20' }))).toEqual({})
    expect(issues(values({ receivedDate: '29/11/2026', receivedTime: '08:00' }))).toEqual({})
    expect(issues(values({ receivedDate: '03/12/2026', receivedTime: '14:21' }))).toEqual({ receivedDate: RECEIVED_AT_IN_FUTURE })
    expect(issues(values({ receivedDate: '31/02/2026', receivedTime: '10:00' }))).toEqual({
      receivedDate: 'Informe a data e a hora do recebimento.',
    })
    expect(issues(values({ receivedDate: '03/12/2026', receivedTime: '25:00' }))).toEqual({
      receivedDate: 'Informe a data e a hora do recebimento.',
    })
    expect(issues(values({ receivedDate: '03/12', receivedTime: '' }))).toEqual({
      receivedDate: 'Informe a data e a hora do recebimento.',
    })
  })

  it('reads the typed day and time in the browser and back (Transactions 20)', () => {
    const instant = toInstant('03/12/2026', '14:20')!
    expect(instant.getTime()).toBe(new Date(2026, 11, 3, 14, 20).getTime())
    expect(localDateTime(instant)).toEqual({ date: '03/12/2026', time: '14:20' })
    expect(toInstant('2026-12-03', '14:20')).toBeNull()
  })

  it('builds the body of the Entrada (Transactions 02 §4.1, Inventory 29)', () => {
    // Transactions 06 · case 05; received_at of Transactions 20
    const receivedAt = new Date(2026, 10, 29, 8, 30).toISOString()
    const receipt = { receivedDate: '29/11/2026', receivedTime: '08:30' }
    expect(toCreateMovementPayload(values({ ...receipt, reason: '  ', notes: '' }))).toEqual({
      movement_type: 'purchase',
      item_id: ITEM_ID,
      quantity: '15',
      unit: 'kg',
      cost: { unit_price: '100.00' },
      received_at: receivedAt,
    })
    expect(
      toCreateMovementPayload(values({ ...receipt, costMode: 'total', cost: '1500.00', reason: 'Fornecedor JB', notes: ' Pedido ' })),
    ).toEqual({
      movement_type: 'purchase',
      item_id: ITEM_ID,
      quantity: '15',
      unit: 'kg',
      cost: { total_value: '1500.00' },
      reason: 'Fornecedor JB',
      notes: 'Pedido',
      received_at: receivedAt,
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
    const byPackage = toCreateMovementPayload(values({ unit: null, packageId: BOX.id, quantity: '2', cost: '1080' }))
    const byUnit = toCreateMovementPayload(values())
    expect(byPackage).toMatchObject({ movement_type: 'purchase', package_id: BOX.id, quantity: '2' })
    expect(byPackage).not.toHaveProperty('unit')
    expect(byUnit).toMatchObject({ unit: 'kg' })
    expect(byUnit).not.toHaveProperty('package_id')
  })
})

describe('movement form · supplier of the Entrada (Transactions 23)', () => {
  const NOW = new Date(2026, 11, 3, 14, 20)

  it('4: the defaults start without a supplier', () => {
    expect(movementFormDefaults(NOW).supplierId).toBeNull()
  })

  it('5: an Entrada with a supplier sends supplier_id', () => {
    expect(toCreateMovementPayload(values({ supplierId: SUPPLIER_ID }))).toMatchObject({ movement_type: 'purchase', supplier_id: SUPPLIER_ID })
  })

  it('6: an Entrada without a supplier sends the body of today, without the key', () => {
    expect(toCreateMovementPayload(values())).not.toHaveProperty('supplier_id')
  })

  it('7: Saída, Perda and Ajuste never send supplier_id', () => {
    for (const kind of ['production_use', 'waste', 'stock_adjustment'] as const) {
      const payload = toCreateMovementPayload(values({ kind, supplierId: SUPPLIER_ID, reason: 'Conferência do estoque' }))
      expect(payload).not.toHaveProperty('supplier_id')
    }
  })

  it('8: the schema has no rule about the supplier (the API checks the link)', () => {
    expect(errors(values({ supplierId: SUPPLIER_ID }))).toEqual({})
  })
})
