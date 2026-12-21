import { describe, expect, it } from 'vitest'

import type { SupplierItemRef } from '../types'
import { usePendingItemChanges } from './usePendingItemChanges'

function ref(id: string): SupplierItemRef {
  return { id, name: `Insumo ${id}`, sku: null, category_name: 'Secos', unit: 'kg', base_unit: 'g', is_active: true }
}

describe('usePendingItemChanges (Purchasing 04 §8.5)', () => {
  it('links an item and refuses the same item again', () => {
    // case 7
    const pending = usePendingItemChanges()

    expect(pending.linkItem(ref('a'), null)).toBe(true)
    expect(pending.linkItem(ref('a'), '10.0000')).toBe(false)
    expect(pending.changes.value.link).toHaveLength(1)
  })

  it('records a new price with the page, removes it when it goes back to the saved one, and null equals null', () => {
    // case 8
    const pending = usePendingItemChanges()
    const target = { itemId: 'x', serverPrice: '10.0000' }

    pending.setPrice(target, '12.5000', 2)
    expect(pending.changes.value.setPrice).toEqual([{ itemId: 'x', price: '12.5000', page: 2 }])
    pending.setPrice(target, '10', 2)
    expect(pending.changes.value.setPrice).toEqual([])

    const noPrice = { itemId: 'y', serverPrice: null }
    pending.setPrice(noPrice, '5.0000', 1)
    pending.setPrice(noPrice, null, 1)
    expect(pending.changes.value.setPrice).toEqual([])
  })

  it('changes the price of an item waiting to be linked without creating an operation', () => {
    // case 9
    const pending = usePendingItemChanges()
    pending.linkItem(ref('a'), null)

    pending.setPrice({ itemId: 'a', serverPrice: null }, '9.9000', 1)

    expect(pending.changes.value.link[0]!.price).toBe('9.9000')
    expect(pending.changes.value.setPrice).toEqual([])
    expect(pending.operations.value).toBe(1)
  })

  it('removes a pending link, unlinks (dropping the price operation) and undoes an unlink', () => {
    // case 10
    const pending = usePendingItemChanges()
    pending.linkItem(ref('a'), null)
    pending.removeLink('a')
    expect(pending.changes.value.link).toEqual([])

    pending.setPrice({ itemId: 'x', serverPrice: '1.0000' }, '2.0000', 1)
    pending.unlink('x', 1)
    expect(pending.changes.value.setPrice).toEqual([])
    expect(pending.changes.value.unlink).toEqual([{ itemId: 'x', page: 1 }])
    pending.undoUnlink('x')
    expect(pending.changes.value.unlink).toEqual([])
  })

  it('never keeps an item in two lists', () => {
    // case 11
    const pending = usePendingItemChanges()

    pending.setPrice({ itemId: 'x', serverPrice: '1.0000' }, '2.0000', 1)
    pending.unlink('x', 1)
    pending.setPrice({ itemId: 'x', serverPrice: '1.0000' }, '3.0000', 1)

    const { link, setPrice, unlink } = pending.changes.value
    const ids = [...link.map((entry) => entry.item.id), ...setPrice.map((entry) => entry.itemId), ...unlink.map((entry) => entry.itemId)]
    expect(new Set(ids).size).toBe(ids.length)
  })

  it('refuses new operations at 100 but lets an item that already has one change its price', () => {
    // case 12
    const pending = usePendingItemChanges()
    for (let index = 0; index < 99; index++) pending.linkItem(ref(`i${index}`), null)
    pending.setPrice({ itemId: 'saved', serverPrice: '1.0000' }, '2.0000', 1) // the 100th
    expect(pending.operations.value).toBe(100)

    expect(pending.linkItem(ref('extra'), null)).toBe(false)
    expect(pending.unlink('other', 1)).toBe(false)
    expect(pending.setPrice({ itemId: 'saved', serverPrice: '1.0000' }, '3.0000', 1)).toBe(true)
    expect(pending.changes.value.setPrice[0]!.price).toBe('3.0000')
    expect(pending.atLimit.value).toBe(true)
  })

  it('clears everything', () => {
    // case 13
    const pending = usePendingItemChanges()
    pending.linkItem(ref('a'), null)
    pending.unlink('x', 1)

    pending.clear()

    expect(pending.operations.value).toBe(0)
  })
})
