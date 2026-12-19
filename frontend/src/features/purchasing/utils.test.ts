import { describe, expect, it } from 'vitest'

import { ApiError } from '@/shared/api/errors'

import { BOX, cancelledPurchase, closedPurchase, correctedFlour, DELIVERY_1, DELIVERY_2, FLOUR_REF, GENERATED_AT, itemSupplier, line, ORDER_ITEMS, placedPurchase, recommendation, reversedFlour, STOCK, SUPPLIER_REF, TINS_REF } from './purchase.fixtures'
import type { PendingItemChanges, PurchaseDraftValues, PurchaseListEntry, Supplier, SupplierEditValues, SupplierItem, SupplierItemRef } from './types'
import {
  buildUpdatePayload,
  canCancel,
  canClose,
  cancelledNote,
  closedNotice,
  correctionNote,
  pendingLines,
  toActionFeedback,
  toCorrectBody,
  deliveredText,
  deliveryLinesWithTrail,
  deliveryTitle,
  deliveryTotal,
  nowParts,
  orderLines,
  pendingBadge,
  pendingNote,
  receiveProgress,
  sortOrders,
  toDeliveryBody,
  toDeliveryErrors,
  toInstant,
  dailyText,
  forecastBadge,
  lineFromRecommendation,
  visibleRecommendations,
  countDraftChanges,
  draftsNoun,
  draftTotals,
  estimateLine,
  forecastText,
  lastPurchaseText,
  quantityDisplay,
  quantityText,
  referenceText,
  supplierOptionLabel,
  toItemsBody,
  toLineErrors,
  toUpdateBody,
  formatDateTime,
  purchaseDateText,
  purchasesNoun,
  purchaseStatusKey,
  supplierNamesText,
  cloneEditValues,
  countChanges,
  effectiveItemCount,
  formatUnitPrice,
  itemMeta,
  priceUpdateText,
  toEditValues,
  toItemErrors,
  toItemsBlock,
} from './utils'

const SUPPLIER: Supplier = {
  id: '8b0e0f5e-6f0e-4d0a-9c7e-0a1b2c3d4e5f',
  name: 'Distribuidora Alvorada',
  description: null,
  is_active: true,
  vendors: [
    { id: '9c1f1a6f-7a1f-4e1b-8d8f-1b2c3d4e5f60', name: 'Mariana Souza', phone: '11987654321', is_primary: true },
    { id: '9c1f1a6f-7a1f-4e1b-8d8f-1b2c3d4e5f61', name: 'Renata Faria', phone: '11974560011', is_primary: false },
  ],
  item_count: 4,
  created_at: '2026-09-03T10:00:00.000Z',
  updated_at: '2026-12-15T14:03:11.204Z',
}
const TOKEN = SUPPLIER.updated_at

function edited(change: (values: SupplierEditValues) => void): { base: SupplierEditValues; now: SupplierEditValues } {
  const base = toEditValues(SUPPLIER)
  const now = cloneEditValues(base)
  change(now)
  return { base, now }
}

describe('toEditValues (Purchasing 03 §7)', () => {
  it('turns a null description into an empty text, formats phones and gives each line its own key', () => {
    // case 1
    const values = toEditValues(SUPPLIER)

    expect(values.description).toBe('')
    expect(values.vendors.map((vendor) => vendor.phone)).toEqual(['(11) 98765-4321', '(11) 97456-0011'])
    expect(new Set(values.vendors.map((vendor) => vendor.key)).size).toBe(2)
  })
})

describe('buildUpdatePayload (Purchasing 03 §8.3)', () => {
  it('sends only the token when nothing changed', () => {
    // case 2
    const { base, now } = edited(() => {})

    expect(buildUpdatePayload(base, now, TOKEN)).toEqual({ expected_updated_at: TOKEN })
  })

  it('sends the name and the token when only the name changed', () => {
    // case 3
    const { base, now } = edited((values) => (values.name = ' Alvorada Nova '))

    expect(buildUpdatePayload(base, now, TOKEN)).toEqual({ expected_updated_at: TOKEN, name: 'Alvorada Nova' })
  })

  it('clears the description with null and leaves an equal one out', () => {
    // case 4
    const base = { ...toEditValues(SUPPLIER), description: 'Secos' }
    const cleared = { ...base, description: '  ' }

    expect(buildUpdatePayload(base, cleared, TOKEN).description).toBeNull()
    expect(buildUpdatePayload(base, { ...base }, TOKEN)).not.toHaveProperty('description')
  })

  it('sends the situation when it changed', () => {
    // case 5
    const { base, now } = edited((values) => (values.is_active = false))

    expect(buildUpdatePayload(base, now, TOKEN)).toEqual({ expected_updated_at: TOKEN, is_active: false })
  })

  it('sends the whole vendor list: existing with id, new without, removed absent, digits only', () => {
    // case 6
    const { base, now } = edited((values) => {
      values.vendors[0]!.name = 'Mariana Souza Lima'
      values.vendors.pop() // Renata leaves
      values.vendors.push({ key: 'n1', id: null, name: 'Bruno Dias', phone: '(11) 91234-5678', is_primary: false })
    })

    expect(buildUpdatePayload(base, now, TOKEN).vendors).toEqual([
      { id: SUPPLIER.vendors[0]!.id, name: 'Mariana Souza Lima', phone: '11987654321', is_primary: true },
      { name: 'Bruno Dias', phone: '11912345678', is_primary: false },
    ])
  })

  it('treats swapping the primary as a change of the vendors', () => {
    // case 7
    const { base, now } = edited((values) => {
      values.vendors[0]!.is_primary = false
      values.vendors[1]!.is_primary = true
    })

    expect(buildUpdatePayload(base, now, TOKEN).vendors).toHaveLength(2)
  })

  it('carries the items block only when it has an operation', () => {
    // case 8
    const { base, now } = edited(() => {})
    const empty = { link: [], set_price: [], unlink: [] }
    const block = { link: [{ item_id: 'a', price: '10.0000' }], set_price: [], unlink: [] }

    expect(buildUpdatePayload(base, now, TOKEN, empty)).not.toHaveProperty('items')
    expect(buildUpdatePayload(base, now, TOKEN, block).items).toEqual(block)
  })
})

describe('countChanges', () => {
  it('counts name, description and situation once each', () => {
    // case 9
    const { base, now } = edited((values) => {
      values.name = 'Outro'
      values.description = 'Nova'
      values.is_active = false
    })

    expect(countChanges(base, now)).toBe(3)
  })

  it('counts an added and a removed vendor, adds the item operations and returns to zero when undone', () => {
    // case 9
    const { base, now } = edited((values) => {
      values.vendors.pop()
      values.vendors.push({ key: 'n1', id: null, name: 'Bruno Dias', phone: '(11) 91234-5678', is_primary: false })
    })

    expect(countChanges(base, now)).toBe(2)
    expect(countChanges(base, now, 3)).toBe(5)
    expect(countChanges(base, cloneEditValues(base))).toBe(0)
    const typedAndUndone = cloneEditValues(base)
    typedAndUndone.name = 'Outro'
    typedAndUndone.name = base.name
    expect(countChanges(base, typedAndUndone)).toBe(0)
  })
})

const REF: SupplierItemRef = {
  id: '3c2a0f5e-6f0e-4d0a-9c7e-0a1b2c3d4e5f',
  name: 'Leite integral',
  sku: 'LT-014',
  category_name: 'Laticínios',
  unit: 'l',
  base_unit: 'ml',
  is_active: true,
}
const EMPTY: PendingItemChanges = { link: [], setPrice: [], unlink: [] }

describe('formatUnitPrice and itemMeta (Purchasing 04 §8.3)', () => {
  it('formats the price per display unit with two to four places', () => {
    // case 1
    expect(formatUnitPrice('24.5000', 'l')).toBe('R$ 24,50 / L')
    expect(formatUnitPrice('0.0125', 'kg')).toBe('R$ 0,0125 / kg')
    expect(formatUnitPrice('1234.5', 'kg')).toBe('R$ 1.234,50 / kg')
  })

  it('shows the SKU and the category, or only the category', () => {
    // case 2
    expect(itemMeta(REF)).toBe('SKU LT-014 · Laticínios')
    expect(itemMeta({ ...REF, sku: null })).toBe('Laticínios')
  })

  it('gives the date and the origin of the last price change, or null without a price', () => {
    // case 3
    const row = (source: SupplierItem['price_source']): SupplierItem => ({
      item: REF,
      price: '24.5000',
      price_updated_at: '2026-12-12T15:00:00.000Z',
      price_source: source,
      linked_at: '2026-09-03T10:00:00.000Z',
    })

    expect(priceUpdateText(row('entry'))).toEqual({ date: '12/12/2026', source: 'Entrada' })
    expect(priceUpdateText({ ...row(null), price: null, price_updated_at: null })).toBeNull()
    expect(
      (['manual', 'entry', 'reversal', 'base_unit_change'] as const).map((source) => priceUpdateText(row(source))!.source),
    ).toEqual(['Manual', 'Entrada', 'Estorno', 'Unidade alterada'])
  })
})

describe('toItemsBlock, toItemErrors and effectiveItemCount', () => {
  it('has no block without an operation', () => {
    // case 4
    expect(toItemsBlock(EMPTY).block).toBeUndefined()
  })

  it('builds the three lists with the ids in the order sent, omitting a missing price on link and keeping null on set_price', () => {
    // case 4
    const changes: PendingItemChanges = {
      link: [{ item: REF, price: null }, { item: { ...REF, id: 'b' }, price: '10.0000' }],
      setPrice: [{ itemId: 'c', price: null, page: 2 }],
      unlink: [{ itemId: 'd', page: 1 }],
    }

    const { block, index } = toItemsBlock(changes)

    expect(block).toEqual({
      link: [{ item_id: REF.id }, { item_id: 'b', price: '10.0000' }],
      set_price: [{ item_id: 'c', price: null }],
      unlink: ['d'],
    })
    expect(block!.link[0]).not.toHaveProperty('price')
    expect(index).toEqual({ link: [REF.id, 'b'], set_price: ['c'], unlink: ['d'] })
  })

  it('translates the paths of the API back to the item id and ignores other paths', () => {
    // case 5
    const index = { link: ['a', 'b'], set_price: ['c'], unlink: ['d'] }

    expect(
      toItemErrors(
        { 'items.link.1.item_id': 'Já vinculado.', 'items.unlink.0': 'Sem vínculo.', 'items.set_price.5.item_id': 'x', name: 'y', 'is_active': 'z' },
        index,
      ),
    ).toEqual({ b: 'Já vinculado.', d: 'Sem vínculo.' })
  })

  it('adds the pending links and subtracts the pending unlinks', () => {
    // case 6
    const changes: PendingItemChanges = {
      link: [{ item: REF, price: null }, { item: { ...REF, id: 'b' }, price: null }],
      setPrice: [],
      unlink: [{ itemId: 'd', page: 1 }],
    }

    expect(effectiveItemCount(12, changes)).toBe(13)
    expect(effectiveItemCount(12, EMPTY)).toBe(12)
  })
})

const ENTRY: PurchaseListEntry = {
  id: '3c2a1b0f-6f0e-4d0a-9c7e-0a1b2c3d4e5f',
  code: 'CP-0042',
  name: 'Compra',
  status: 'placed',
  receiving: false,
  created_at: '2026-12-10T12:00:00.000Z',
  created_by_name: 'Marina',
  updated_at: '2026-12-10T12:00:00.000Z',
  placed_at: '2026-12-16T12:00:00.000Z',
  completed_at: '2026-12-17T12:00:00.000Z',
  cancelled_at: '2026-12-18T12:00:00.000Z',
  estimated_total: '10.00',
  items_count: 1,
  supplier_names: [],
  suppliers_count: 0,
}

describe('purchase list helpers (Purchasing 05 §8.3)', () => {
  it('shows "receiving" only for a placed purchase with something received', () => {
    // case 9
    expect(purchaseStatusKey({ status: 'placed', receiving: true })).toBe('receiving')
    expect(purchaseStatusKey({ status: 'placed', receiving: false })).toBe('placed')
    expect(purchaseStatusKey({ status: 'completed', receiving: true })).toBe('completed')
  })

  it('writes the date of the fact of each status', () => {
    // case 10
    expect(purchaseDateText({ ...ENTRY })).toBe('Feita em 16/12/2026')
    expect(purchaseDateText({ ...ENTRY, status: 'completed' })).toBe('Concluída em 17/12/2026')
    expect(purchaseDateText({ ...ENTRY, status: 'cancelled' })).toBe('Cancelada em 18/12/2026')
  })

  it('lists the supplier names, adds "+N" and says "Sem fornecedor" without any', () => {
    // case 11
    expect(supplierNamesText([], 0)).toBe('Sem fornecedor')
    expect(supplierNamesText(['A', 'B'], 2)).toBe('A, B')
    expect(supplierNamesText(['A', 'B', 'C'], 5)).toBe('A, B, C +2')
  })

  it('formats the date and time and the nouns in the singular and the plural', () => {
    // case 12
    expect(formatDateTime('2026-12-16T20:40:00.000Z')).toMatch(/^16\/12\/2026 às \d{2}:\d{2}$/)
    expect([purchasesNoun(1), purchasesNoun(2), draftsNoun(1), draftsNoun(0)]).toEqual(['compra', 'compras', 'rascunho', 'rascunhos'])
  })
})

describe('draft helpers (Purchasing 06 §8.3)', () => {
  const kgItem = { unit: 'kg' as const }

  it('converts the quantity to the display unit of the item', () => {
    // case 1
    expect(quantityDisplay('2', 'unit:kg', kgItem, [])).toBe('2.000')
    expect(quantityDisplay('500', 'unit:g', kgItem, [])).toBe('0.500')
    expect(quantityDisplay('3', 'package:44444444-4444-4444-8444-444444444444', { unit: 'un' }, [BOX])).toBe('36.000')
    expect(quantityDisplay('1', 'package:p', { unit: 'l' }, [{ id: 'p', name: 'cx 6 L', factor: '6000.0000' }])).toBe('6.000')
    expect(quantityDisplay('', 'unit:kg', kgItem, [])).toBeNull()
  })

  it('estimates half up in 2 places and gives null without a price or a quantity', () => {
    // case 2
    expect(estimateLine('0.333', '10.0001')).toBe('3.33')
    expect(estimateLine('0.100', '10.0500')).toBe('1.01')
    expect(estimateLine('2.000', null)).toBeNull()
    expect(estimateLine(null, '10.0000')).toBeNull()
  })

  it('sums the lines with a price and counts those without', () => {
    // case 3
    const priced = line({ quantity: '2' })
    const noPrice = line({ key: 'b', quantity: '1', referencePrice: null, referenceSource: null })
    expect(draftTotals([priced, noPrice])).toEqual({ total: '65.80', withoutPrice: 1 })
  })

  it('writes the quantity of a unit and of a package with its detail', () => {
    // case 4
    expect(quantityText(line({ quantity: '8' }))).toEqual({ main: '8 kg', detail: null })
    const cans = line({ item: TINS_REF, measure: `package:${BOX.id}`, quantity: '1', packages: [BOX] })
    expect(quantityText(cans)).toEqual({ main: '1 cx 12 un', detail: '= 12 un' })
    expect(quantityText(line({ quantity: '' }))).toEqual({ main: '', detail: null })
  })

  it('forecasts the end of the stock: urgent under 7 days, none without a base', () => {
    // case 5
    const now = new Date('2026-12-18T12:00:00.000Z')
    expect(forecastText({ ...STOCK, coverage_days: '2.0' }, now)).toEqual({ text: '~2 dias · 20/12', urgent: true })
    expect(forecastText({ ...STOCK, coverage_days: '9.5' }, now)?.urgent).toBe(false)
    expect(forecastText({ ...STOCK, coverage_days: null }, now)).toBeNull()
    expect(forecastText(null, now)).toBeNull()
  })

  it('labels the supplier options and the reference price', () => {
    // case 6
    expect(supplierOptionLabel(itemSupplier())).toBe('Alvorada — R$ 32,90/kg')
    expect(supplierOptionLabel(itemSupplier({ price: null }))).toBe('Alvorada — sem preço')
    expect(referenceText('5.2000', 'supplier', 'kg')).toBe('R$ 5,20/kg · do fornecedor')
    expect(referenceText('5.2000', 'last_purchase', 'kg')).toBe('R$ 5,20/kg · da última compra')
    expect(referenceText(null, null, 'kg')).toBe('Sem preço')
    expect(lastPurchaseText(null, 'kg')).toBe('Sem compra')
  })

  it('builds the items body by unit or by package, with null for no supplier and the quantity as text', () => {
    // case 7
    const body = toItemsBody([
      line({ quantity: '2.500' }),
      line({ key: 'b', item: TINS_REF, measure: `package:${BOX.id}`, quantity: '3', supplierId: null, packages: [BOX] }),
    ])
    expect(body).toEqual([
      { item_id: FLOUR_REF.id, quantity: '2.500', unit: 'kg', supplier_id: SUPPLIER_REF.id },
      { item_id: TINS_REF.id, quantity: '3', package_id: BOX.id, supplier_id: null },
    ])
  })

  it('sends only the token when nothing changed, the whole list when a line changed, and null for a cleared description', () => {
    // case 8
    const base: PurchaseDraftValues = { name: 'Compra', description: 'Semana', lines: [line()] }
    expect(toUpdateBody(base, base, 'T')).toEqual({ expected_updated_at: 'T' })
    const edited = toUpdateBody({ ...base, lines: [line({ quantity: '3' })] }, base, 'T')
    expect(edited.items).toHaveLength(1)
    expect(edited.name).toBeUndefined()
    expect(toUpdateBody({ ...base, description: '  ' }, base, 'T').description).toBeNull()
    expect(countDraftChanges({ ...base, name: 'Outra', lines: [] }, base)).toBe(2)
  })

  it('maps the API errors of a line to the fields of the form', () => {
    // case 9
    expect(toLineErrors({ 'items.2.supplier_id': 'x', 'items.0.package_id': 'y', 'items.1.quantity': 'z', name: 'n', items: 'm' })).toEqual({
      'lines.2.supplierId': 'x',
      'lines.0.measure': 'y',
      'lines.1.quantity': 'z',
      name: 'n',
      lines: 'm',
    })
  })
})

describe('recommendation helpers (Purchasing 07 §8.3)', () => {
  it('drops the items already in the purchase and keeps the order of the API', () => {
    // case 1
    const items = [recommendation(1), recommendation(2), recommendation(3)]
    expect(visibleRecommendations(items, [items[1]!.item.id]).map((each) => each.item.name)).toEqual(['Insumo 1', 'Insumo 3'])
  })

  it('builds the "Acaba em" badge from the coverage, rounded, with the forecast date', () => {
    // case 2
    const date = new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: '2-digit' }).format(new Date(new Date(GENERATED_AT).getTime() + 2.6 * 86_400_000))
    expect(forecastBadge(recommendation(1, { coverage_days: '2.6' }), GENERATED_AT)).toEqual({ label: 'Acaba em ~3 dias', detail: `previsão ${date}` })
    expect(forecastBadge(recommendation(1, { coverage_days: '1.2' }), GENERATED_AT).label).toBe('Acaba em ~1 dia')
    expect(forecastBadge(recommendation(1, { coverage_days: '0.4' }), GENERATED_AT).label).toBe('Acaba em menos de 1 dia')
  })

  it('shows "Abaixo do mínimo" with the minimum, and prefers the coverage when both reasons apply', () => {
    // case 3
    const below = recommendation(1, { reasons: ['below_min'], min_stock: '5.000', item: { ...recommendation(1).item, unit: 'l', base_unit: 'ml' } })
    expect(forecastBadge(below, GENERATED_AT)).toEqual({ label: 'Abaixo do mínimo', detail: 'mínimo 5 L' })
    expect(forecastBadge(recommendation(1, { reasons: ['below_min', 'coverage'] }), GENERATED_AT).label).toBe('Acaba em ~3 dias')
  })

  it('writes the daily use with the display unit', () => {
    // case 4
    expect(dailyText(recommendation(1, { daily_consumption: '3.700' }))).toBe('3,7 kg/dia')
    expect(dailyText(recommendation(1, { daily_consumption: '6.000', item: { ...recommendation(1).item, unit: 'un', base_unit: 'un' } }))).toBe('6 un/dia')
  })

  it('turns a suggestion into a line with a blank quantity, the display unit, the supplier and unknown packages', () => {
    // case 5
    const result = lineFromRecommendation(recommendation(1))
    expect(result).toMatchObject({ quantity: '', measure: 'unit:kg', supplierId: SUPPLIER_REF.id, packages: null, referencePrice: null })
    expect(result.stock).toEqual({ balance: '12.500', projected_balance: '12.500', daily_consumption: '3.700', coverage_days: '2.6' })
    expect(lineFromRecommendation(recommendation(1, { suggested_supplier: null, suggested_supplier_source: null })).supplierId).toBeNull()
  })
})

describe('receiving helpers (Purchasing 08 §8.3)', () => {
  const purchase = placedPurchase()
  const alvorada = purchase.orders[3]!
  const none = purchase.orders[1]!
  const horta = purchase.orders[2]!
  const sol = purchase.orders[0]!

  it('sorts the Pedidos: partial, awaiting, "Sem fornecedor" with pending, delivered, cancelled', () => {
    // case 1
    const cancelled = { ...horta, status: 'cancelled' as const, pending_count: 0, supplier: { ...horta.supplier!, name: 'Cancelado' } }
    const sorted = sortOrders([sol, none, cancelled, horta, alvorada])
    expect(sorted.map((order) => order.supplier?.name ?? 'Sem fornecedor')).toEqual(['Alvorada', 'Horta Verde', 'Sem fornecedor', 'Laticínios Sol', 'Cancelado'])
  })

  it('counts the progress without the cancelled lines and the Pedidos still to receive', () => {
    // case 2
    const withCancelled = { ...purchase, items: purchase.items.map((each, index) => (index === 3 ? { ...each, status: 'cancelled' as const } : each)) }
    expect(receiveProgress(purchase)).toEqual({ received: 2, total: 5, pending: 3, ordersToReceive: 3 })
    expect(receiveProgress(withCancelled)).toMatchObject({ received: 2, total: 4, pending: 2 })
  })

  it('separates the lines of a Pedido and of a delivery', () => {
    // case 3
    expect(orderLines(purchase, alvorada).pending.map((each) => each.item.name)).toEqual(['Milho em lata'])
    expect(orderLines(purchase, alvorada).received.map((each) => each.item.name)).toEqual(['Farinha de trigo'])
    expect(deliveryLinesWithTrail(purchase, DELIVERY_1).map((each) => each.item.name)).toEqual(['Farinha de trigo'])
    expect(deliveryLinesWithTrail(purchase, DELIVERY_2).map((each) => each.item.name)).toEqual(['Leite integral'])
  })

  it('notes a missed line and badges it "Pendente"; without a delivery it is "Aguardando"', () => {
    // case 4
    const [corn, tomato] = [purchase.items[1]!, purchase.items[2]!]
    expect(pendingNote(corn)).toMatch(/^H-012 · não veio na entrega de \d{2}\/\d{2}$/)
    expect(pendingBadge(corn)).toEqual({ label: 'Pendente', tone: 'amber' })
    expect(pendingNote(tomato)).toBe('HF-03')
    expect(pendingBadge(tomato)).toEqual({ label: 'Aguardando', tone: 'neutral' })
  })

  it('titles a delivery and tells when a Pedido was delivered, with one or two deliveries', () => {
    // case 5
    expect(deliveryTitle(DELIVERY_1)).toMatch(/^Entrega de \d{2}\/\d{2}\/2026 às \d{2}:\d{2}$/)
    expect(deliveredText(sol)).toMatch(/^Entregue em \d{2}\/12\/2026 às \d{2}:\d{2} · por Marina Lopes$/)
    expect(deliveredText({ ...sol, deliveries: [DELIVERY_2, DELIVERY_1] })).toMatch(/^2 entregas · última em /)
  })

  it('builds the body with units, packages, missed lines and the time zone of the browser', () => {
    // case 6
    const pending = [purchase.items[1]!, { ...purchase.items[2]!, unit: null, package: BOX }]
    const lines = [
      { purchaseItemId: pending[0]!.id, missed: false, quantity: '24', totalValue: '84.00' },
      { purchaseItemId: pending[1]!.id, missed: true, quantity: '5', totalValue: '' },
    ]
    const body = toDeliveryBody(alvorada, pending, lines, { date: '18/12/2026', time: '14:40' }, false)
    expect(body.supplier_id).toBe(SUPPLIER_REF.id)
    expect(body.received).toEqual([{ purchase_item_id: pending[0]!.id, quantity: '24', unit: 'un', total_value: '84.00' }])
    expect(body.missed).toEqual([pending[1]!.id])
    expect(body.received_at).toBe(new Date(2026, 11, 18, 14, 40).toISOString())

    const byPackage = toDeliveryBody(horta, [pending[1]!], [{ ...lines[1]!, missed: false, totalValue: '50.00' }], { date: '18/12/2026', time: '14:40' }, true)
    expect(byPackage.received[0]).toMatchObject({ package_id: BOX.id, total_value: '50.00' })
    expect(byPackage.received[0]).not.toHaveProperty('unit')
    expect(byPackage.without_supplier).toBe(true)
    expect(toDeliveryBody(none, [pending[0]!], [lines[0]!], { date: '18/12/2026', time: '14:40' }, false).supplier_id).toBeNull()
  })

  it('totals only the lines that came', () => {
    // case 7
    expect(
      deliveryTotal([
        { purchaseItemId: 'a', missed: false, quantity: '1', totalValue: '10.50' },
        { purchaseItemId: 'b', missed: true, quantity: '1', totalValue: '99.00' },
        { purchaseItemId: 'c', missed: false, quantity: '1', totalValue: '' },
        { purchaseItemId: 'd', missed: false, quantity: '1', totalValue: '4.50' },
      ]),
    ).toBe('15.00')
  })

  it('maps the field of the API to the line SENT, not to the pending one', () => {
    // case 8
    const error = new ApiError(422, 'VALIDATION_ERROR', 'Dados inválidos', { 'received.1.total_value': 'Valor inválido', received_at: 'No futuro' })
    const feedback = toDeliveryErrors(error, ['first-sent', 'second-sent'])
    expect(feedback.lines).toEqual({ 'second-sent': { totalValue: 'Valor inválido' } })
    expect(feedback.when).toBe('No futuro')
    expect(feedback.modal).toBeNull()
    expect(toDeliveryErrors(new ApiError(500, 'INTERNAL_ERROR', 'Falhou'), []).modal).toBe('Falhou')
  })

  it('reads typed days and times strictly and writes now in the mask', () => {
    // case 9
    expect(toInstant('31/02/2026', '10:00')).toBeNull()
    expect(toInstant('18/12/2026', '24:00')).toBeNull()
    expect(toInstant('18/12/2026', '23:59')?.getHours()).toBe(23)
    expect(nowParts(new Date(2026, 11, 3, 9, 5))).toEqual({ date: '03/12/2026', time: '09:05' })
    expect(ORDER_ITEMS.flour.name).toBe('Farinha de trigo')
  })
})

describe('closing helpers (Purchasing 09 §8.3)', () => {
  const placed = placedPurchase()

  it('lists the pending lines with their supplier, "Sem fornecedor" included', () => {
    // case 1
    expect(pendingLines(placed).map((each) => [each.item.item.name, each.supplierName])).toEqual([
      ['Milho em lata', 'Alvorada'],
      ['Tomate', 'Horta Verde'],
      ['Sal refinado', 'Sem fornecedor'],
    ])
  })

  it('knows when a purchase can be closed and cancelled', () => {
    // case 2
    expect(canClose(placed)).toBe(true)
    expect(canClose(closedPurchase())).toBe(false)
    expect(canClose({ ...placed, items: placed.items.map((each) => ({ ...each, status: 'received' as const })) })).toBe(false)
    expect(canCancel(placed)).toEqual({ visible: true, enabled: false })
    expect(canCancel({ ...placed, active_receipts: 0 })).toEqual({ visible: true, enabled: true })
    expect(canCancel(closedPurchase({ active_receipts: 0 }))).toEqual({ visible: true, enabled: true })
    expect(canCancel(cancelledPurchase())).toEqual({ visible: false, enabled: false })
  })

  it('notes a correction with the receipt it replaced', () => {
    // case 3
    expect(correctionNote(correctedFlour())).toMatch(/^Corrigido em \d{2}\/12 · antes 8 kg por R\$ 302,40$/)
    expect(correctionNote(placed.items[0]!)).toBeNull()
    const twice = correctedFlour()
    const third = { ...twice.receipt!, id: 'eeeeeeee-eeee-4eee-8eee-eeeeeeeeeee8', quantity: '6.000', total_value: '250.00', replaces_receipt_id: twice.receipt!.id }
    const again = { ...twice, receipt: third, receipts: [...twice.receipts.map((each) => ({ ...each, status: 'reversed' as const })), third] }
    expect(correctionNote(again)).toMatch(/antes 7 kg por R\$ 280,00$/)
  })

  it('tells a cancelled receipt from a pending line cancelled by the close', () => {
    // case 4
    expect(cancelledNote(reversedFlour())).toBe('Recebimento cancelado · Entrega recusada na conferência')
    expect(cancelledNote(closedPurchase().items[1]!)).toBe('Cancelado · Fornecedor sem estoque')
    expect(cancelledNote(placed.items[1]!)).toBeNull()
  })

  it('writes the notice of a cancelled purchase, of a purchase closed with cancelled lines, and none for a plain completion', () => {
    // case 5
    expect(closedNotice(cancelledPurchase())?.text).toMatch(/^Compra cancelada em \d{2}\/12\/2026 por Marina Lopes: Comprada por engano$/)
    expect(closedNotice(closedPurchase())?.text).toMatch(/^Compra concluída em \d{2}\/12\/2026\. 3 insumos pendentes foram cancelados: Fornecedor sem estoque$/)
    const plain = closedPurchase()
    expect(closedNotice({ ...plain, items: plain.items.map((each) => ({ ...each, status: 'received' as const })) })).toBeNull()
  })

  it('keeps a reversed receipt in its delivery', () => {
    // case 6
    const source = { ...placed, items: placed.items.map((each, index) => (index === 0 ? reversedFlour() : each)) }
    expect(deliveryLinesWithTrail(source, DELIVERY_1).map((each) => each.item.name)).toEqual(['Farinha de trigo'])
  })

  it('turns an API error into the place where the dialog shows it', () => {
    expect(toActionFeedback(new ApiError(422, 'INVALID_PASSWORD', 'Senha incorreta.')).fields.password).toBe('Senha incorreta.')
    expect(toActionFeedback(new ApiError(409, 'ITEM_NOT_RECEIVED', 'Mudou.')).gone).toBe('Mudou.')
    expect(toActionFeedback(new ApiError(409, 'INSUFFICIENT_STOCK', 'Sem saldo.')).alert).toBe('Sem saldo.')
    expect(toActionFeedback(new ApiError(422, 'VALIDATION_ERROR', 'x', { total_value: 'Inválido' })).fields.totalValue).toBe('Inválido')
    expect(toActionFeedback(new ApiError(404, 'PURCHASE_NOT_FOUND', 'x')).notFound).toBe(true)
  })

  it('builds the correction body with the unit or package of the receipt, no received_at, the password as typed', () => {
    const receipt = placed.items[0]!.receipt!
    const form = { quantity: '7', totalValue: '280.00', withoutSupplier: false, reason: '  Valor digitado errado  ', password: ' p ' }
    const body = toCorrectBody(receipt, form, 'kg', true)
    expect(body).toEqual({ quantity: '7', unit: 'kg', total_value: '280.00', without_supplier: false, reason: 'Valor digitado errado', password: ' p ' })
    expect(toCorrectBody({ ...receipt, supplier: null }, form, 'kg', true).without_supplier).toBe(true)
    expect(toCorrectBody({ ...receipt, unit: null, package: BOX }, form, 'kg', true)).toMatchObject({ package_id: BOX.id })
  })
})
