import { describe, expect, it } from 'vitest'
import { nextTick, ref } from 'vue'

import { itemSupplier, line, purchase, SUPPLIER_REF, TINS_REF } from '../purchase.fixtures'
import type { Purchase, PurchaseDraftValues } from '../types'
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

describe('usePurchaseDraftForm with a seed (Purchasing 17 §8.3)', () => {
  const seedValues = (): PurchaseDraftValues => ({ name: 'Hortifrúti da semana', description: 'Toda segunda', lines: [line({ quantity: '' })] })

  it('starts with the seed in the values, an empty baseline and a dirty form', () => {
    // case 7
    const form = usePurchaseDraftForm(ref<Purchase | null>(null), ref(seedValues()))

    expect(form.values.name).toBe('Hortifrúti da semana')
    expect(form.values.description).toBe('Toda segunda')
    expect(form.lines.value.map((each) => each.key)).toEqual([line().key])
    expect(form.baseline.value).toEqual({ name: '', description: '', lines: [] })
    expect(form.isDirty.value).toBe(true)
    expect(form.values.lines[0]).not.toBe(seedValues().lines[0])
  })

  it('takes a seed that arrives later once, and never overwrites what was already touched', async () => {
    // case 8
    const seed = ref<PurchaseDraftValues | null>(null)
    const form = usePurchaseDraftForm(ref<Purchase | null>(null), seed)
    expect(form.values.name).toBe('')
    expect(form.isDirty.value).toBe(false)

    seed.value = seedValues()
    await nextTick()
    expect(form.values.name).toBe('Hortifrúti da semana')
    expect(form.isDirty.value).toBe(true)

    form.values.name = 'Meu nome'
    seed.value = { ...seedValues(), name: 'Outro' }
    await nextTick()
    expect(form.values.name).toBe('Meu nome')

    const lateSeed = ref<PurchaseDraftValues | null>(null)
    const touched = usePurchaseDraftForm(ref<Purchase | null>(null), lateSeed)
    touched.values.name = 'Digitei antes'
    lateSeed.value = seedValues()
    await nextTick()
    expect(touched.values.name).toBe('Digitei antes')
    expect(touched.lines.value).toHaveLength(0)
  })
})
