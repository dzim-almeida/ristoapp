import { describe, expect, it } from 'vitest'

import type { SupplierOption } from '../types'
import { useNewItemSuppliers } from './useNewItemSuppliers'

const option = (index: number, vendor: string | null = 'Rafael Souza'): SupplierOption => ({
  id: `6f1c0b52-1c2d-4e3f-8a4b-5c6d7e8f9a${String(index).padStart(2, '0')}`,
  name: `Fornecedor ${index}`,
  is_active: true,
  primary_vendor: vendor ? { name: vendor } : null,
})

describe('useNewItemSuppliers', () => {
  it('5: adds a supplier with name, vendor and no price', () => {
    const list = useNewItemSuppliers()
    expect(list.add(option(1))).toBe(true)
    expect(list.rows.value).toEqual([{ supplierId: option(1).id, name: 'Fornecedor 1', vendorName: 'Rafael Souza', price: null }])
  })

  it('6: does not add the same supplier twice', () => {
    const list = useNewItemSuppliers()
    list.add(option(1))
    expect(list.add(option(1))).toBe(false)
    expect(list.rows.value).toHaveLength(1)
  })

  it('7: stops at 20', () => {
    const list = useNewItemSuppliers()
    for (let index = 0; index < 20; index++) list.add(option(index))
    expect(list.atLimit.value).toBe(true)
    expect(list.add(option(20))).toBe(false)
    expect(list.rows.value).toHaveLength(20)
  })

  it('8: removes only the chosen one', () => {
    const list = useNewItemSuppliers()
    list.add(option(1))
    list.add(option(2))
    list.remove(option(1).id)
    expect(list.rows.value.map((row) => row.name)).toEqual(['Fornecedor 2'])
  })

  it('9: changes the price of one row', () => {
    const list = useNewItemSuppliers()
    list.add(option(1))
    list.add(option(2))
    list.setPrice(option(2).id, '24.5000')
    expect(list.rows.value.map((row) => row.price)).toEqual([null, '24.5000'])
  })

  it('10: clears the prices and says whether there was one', () => {
    const list = useNewItemSuppliers()
    list.add(option(1))
    expect(list.clearPrices()).toBe(false)
    list.setPrice(option(1).id, '3')
    expect(list.clearPrices()).toBe(true)
    expect(list.rows.value).toHaveLength(1)
    expect(list.rows.value[0]!.price).toBeNull()
  })

  it('11: clear empties the list', () => {
    const list = useNewItemSuppliers()
    list.add(option(1))
    list.clear()
    expect(list.rows.value).toEqual([])
  })

  it('12: keeps the order of the choice', () => {
    const list = useNewItemSuppliers()
    list.add(option(3))
    list.add(option(1))
    expect(list.rows.value.map((row) => row.name)).toEqual(['Fornecedor 3', 'Fornecedor 1'])
  })
})
