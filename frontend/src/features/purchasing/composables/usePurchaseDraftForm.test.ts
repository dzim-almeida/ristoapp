import { describe, expect, it } from 'vitest'
import { ref } from 'vue'

import { itemSupplier, line, purchase, SUPPLIER_REF, TINS_REF } from '../purchase.fixtures'
import type { Purchase } from '../types'
import { usePurchaseDraftForm } from './usePurchaseDraftForm'

const empty = () => usePurchaseDraftForm(ref<Purchase | null>(null))

describe('usePurchaseDraftForm (Purchasing 06 §8.4)', () => {
  it('adds a line at the end and opens it; the same item again is ignored', () => {
    // case 20
    const form = empty()

    expect(form.addLine(line())).toBe(true)
    expect(form.addLine(line({ quantity: '9' }))).toBe(false)

    expect(form.lines.value).toHaveLength(1)
    expect(form.openKey.value).toBe(line().key)
  })

  it('counts name, a new line, a changed line and a removed line as 4 changes', () => {
    // case 21
    const form = usePurchaseDraftForm(ref(purchase({ items: [purchase().items[0]!, { ...purchase().items[0]!, id: 'x'.padEnd(36, '0'), item: TINS_REF, unit: 'un', quantity: '1.000' }] })))
    expect(form.changeCount.value).toBe(0)

    form.values.name = 'Outro nome'
    form.addLine(line({ key: 'new', item: { ...TINS_REF, id: 'new' } }))
    form.updateLine(line().key, { quantity: '5' })
    form.removeLine(TINS_REF.id)

    expect(form.changeCount.value).toBe(4)
    expect(form.isDirty.value).toBe(true)
  })

  it('goes back to the baseline on discard and takes a new baseline on reseed', () => {
    // case 22
    const form = usePurchaseDraftForm(ref(purchase()))
    form.values.name = 'Mudei'
    form.updateLine(line().key, { quantity: '9' })

    form.discard()
    expect(form.values.name).toBe('Compra da semana')
    expect(form.changeCount.value).toBe(0)

    form.values.name = 'Outra vez'
    form.reseed(purchase({ name: 'Do servidor' }))
    expect([form.values.name, form.changeCount.value]).toEqual(['Do servidor', 0])
  })

  it('takes the price of the supplier when it changes, then the last purchase, then none', () => {
    // case 23
    const form = empty()
    form.addLine(line({ referencePrice: null, referenceSource: null, supplierId: null, supplierName: null }))

    form.setSupplier(line().key, itemSupplier({ price: '40.0000' }))
    expect(form.lines.value[0]).toMatchObject({ referencePrice: '40.0000', referenceSource: 'supplier', supplierId: SUPPLIER_REF.id, supplierName: 'Alvorada' })

    form.setSupplier(line().key, null)
    expect(form.lines.value[0]).toMatchObject({ referencePrice: '30.0000', referenceSource: 'last_purchase', supplierId: null })

    form.updateLine(line().key, { lastPurchasePrice: null })
    form.setSupplier(line().key, itemSupplier({ price: null }))
    expect(form.lines.value[0]).toMatchObject({ referencePrice: null, referenceSource: null })
  })

  it('copies reactive values into the baseline without breaking', () => {
    // case 24
    const form = usePurchaseDraftForm(ref(purchase()))

    expect(() => form.reseed(purchase({ name: 'Nova' }))).not.toThrow()
    expect(() => form.snapshot()).not.toThrow()
    expect(form.baseline.value.lines[0]?.item.name).toBe('Farinha de trigo')
  })
})
