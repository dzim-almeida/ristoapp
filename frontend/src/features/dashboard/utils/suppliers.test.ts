import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { NOVEMBER_PURCHASES } from '../test-support/fixtures'
import { overpaidText } from './suppliers'

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['Date'], now: new Date('2026-12-10T12:00:00-03:00') })
})
afterEach(() => {
  vi.useRealTimers()
})

const SUPPLIERS = NOVEMBER_PURCHASES.suppliers!
const TOP = SUPPLIERS.top_overpaid!

describe('overpaidText', () => {
  // case 04
  it('compares both prices of one purchase, without an article before a name', () => {
    expect(overpaidText(SUPPLIERS)).toBe('Laticínios Vale cobrou R$ 39,00/kg em Muçarela. Distribuidora Norte, R$ 36,00/kg.')
  })

  it('dates the price of a supplier that only sold before the period', () => {
    expect(overpaidText({ ...SUPPLIERS, top_overpaid: { ...TOP, reference_date: '2026-09-12' } })).toBe(
      'Laticínios Vale cobrou R$ 39,00/kg em Muçarela. Distribuidora Norte, R$ 36,00/kg em 12/09.',
    )
  })

  it('counts the purchases of one item', () => {
    expect(overpaidText({ ...SUPPLIERS, top_overpaid: { ...TOP, purchases: 3 } })).toBe(
      'Laticínios Vale cobrou mais que Distribuidora Norte em Muçarela, em 3 compras.',
    )
  })

  it('says that more than one supplier charged more for the same item', () => {
    // The total is of both, and the largest one alone would not explain it
    expect(overpaidText({ ...SUPPLIERS, overpaid_value: '140.00' })).toBe(
      'Mais de um fornecedor cobrou acima do menor preço em Muçarela: R$ 36,00/kg, de Distribuidora Norte.',
    )
  })

  it('counts the items when there are several', () => {
    expect(overpaidText({ ...SUPPLIERS, overpaid_items_total: 14 })).toBe('14 insumos custaram mais que em outro fornecedor.')
  })

  it('shows four places when two would show the same price', () => {
    expect(overpaidText({ ...SUPPLIERS, top_overpaid: { ...TOP, unit: 'g', price: '0.0390', reference_price: '0.0386' } })).toContain(
      'cobrou R$ 0,0390/g em Muçarela. Distribuidora Norte, R$ 0,0386/g.',
    )
  })
})
