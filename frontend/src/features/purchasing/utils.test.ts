import { describe, expect, it } from 'vitest'

import { ApiError } from '@/shared/api/errors'

import { rowActions, sourceListText, supplierOptionText, toCreateBody, blankQuantityCount, draftFromList, lineFromListItem, lineFromOption, cloneListValues, countListChanges, listItemFromOption, localToday, nextWeekdayDate, previewNextDates, toCreateListBody, toListErrors, toListValues, toUpdateListBody } from './utils'
import { option } from './purchase.fixtures'
import { LIST_ID, LIST_ORDER, purchaseListDetail, purchaseListItem, purchaseListRow } from './purchase.fixtures'
import { BOX, cancelledPurchase, closedPurchase, correctedFlour, DELIVERY_1, DELIVERY_2, FLOUR_REF, GENERATED_AT, itemSupplier, line, ORDER_ITEMS, placedPurchase, recommendation, reversedFlour, STOCK, SUPPLIER_REF, TINS_REF } from './purchase.fixtures'
import type { PendingItemChanges, PurchaseDraftValues, PurchaseListEntry, Supplier, SupplierEditValues, SupplierItem, SupplierItemRef } from './types'
import {
  buildUpdatePayload,
  canMakePurchase,
  frequencyText,
  listItemMeta,
  listLastOrderText,
  listLastPurchaseText,
  listProblemLabel,
  listsNoun,
  listSupplierText,
  nextDateShort,
  nextDatesText,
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
  formatUnitQuantity,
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
  source_list: null,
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
    expect(quantityText(line({ quantity: '8' }))).toEqual({ main: '8 kg', detail: null, blank: false })
    const cans = line({ item: TINS_REF, measure: `package:${BOX.id}`, quantity: '1', packages: [BOX] })
    expect(quantityText(cans)).toEqual({ main: '1 cx 12 un', detail: '= 12 un', blank: false })
    expect(quantityText(line({ quantity: '' }))).toEqual({ main: '0 kg', detail: null, blank: true })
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
    expect(forecastBadge(below, GENERATED_AT)).toEqual({ label: 'Abaixo do mínimo', detail: 'mínimo 5,00 L' })
    expect(forecastBadge(recommendation(1, { reasons: ['below_min', 'coverage'] }), GENERATED_AT).label).toBe('Acaba em ~3 dias')
  })

  it('writes the daily use with the display unit', () => {
    // case 4
    expect(dailyText(recommendation(1, { daily_consumption: '3.700' }))).toBe('3,70 kg/dia')
    expect(dailyText(recommendation(1, { daily_consumption: '6.000', item: { ...recommendation(1).item, unit: 'un', base_unit: 'un' } }))).toBe('6 un/dia')
  })

  it('writes a quantity with two decimals, and the unit "un" always whole', () => {
    expect(formatUnitQuantity('5.658', 'kg')).toBe('5,66 kg')
    expect(formatUnitQuantity('14141.5', 'kg')).toBe('14.141,50 kg')
    expect(formatUnitQuantity('7', 'l')).toBe('7,00 L')
    expect(formatUnitQuantity('5.658', 'un')).toBe('6 un')
    expect(formatUnitQuantity('55744.4', 'un')).toBe('55.744 un')
    expect(formatUnitQuantity('0', 'un')).toBe('0 un')
  })

  it('turns a suggestion into a line with a blank quantity, the display unit, the supplier and unknown packages', () => {
    // case 5
    const result = lineFromRecommendation(recommendation(1))
    expect(result).toMatchObject({ quantity: '', measure: 'unit:kg', supplierId: SUPPLIER_REF.id, packages: null, referencePrice: null })
    expect(result.stock).toEqual({ balance: '12.500', projected_balance: '12.500', daily_consumption: '3.700', coverage_days: '2.6' })
    expect(lineFromRecommendation(recommendation(1, { suggested_supplier: null, suggested_supplier_source: null })).supplierId).toBeNull()
  })
})

describe('the stock of a line that is not saved yet (daily use and forecast)', () => {
  const PROJECTION = { projected_balance: '8.000', daily_consumption: '2.000', coverage_days: '4.0' }

  it('a line picked in the search carries the projection of its option', () => {
    expect(lineFromOption(option(PROJECTION)).stock).toEqual({ balance: '12.000', ...PROJECTION })
    expect(lineFromOption(option()).stock).toEqual({ balance: '12.000', projected_balance: null, daily_consumption: null, coverage_days: null })
  })

  it('a line picked in the search shows the last purchase of its option, or none', () => {
    expect(lineFromOption(option()).lastPurchase).toEqual({ unit_price: '3.2000', date: '2026-12-12T13:00:00.000Z' })
    expect(lineFromOption(option({ last_purchase: null, last_purchase_price: null })).lastPurchase).toBeNull()
  })

  it('a line made from a list item carries the projection of the item', () => {
    expect(lineFromListItem(purchaseListItem(PROJECTION)).stock).toEqual({ balance: '6.000', ...PROJECTION })
  })

  it('a list item picked in the form keeps the projection of its option', () => {
    expect(listItemFromOption(option(PROJECTION), 0)).toMatchObject(PROJECTION)
  })
})

describe('nextWeekdayDate (Começa em of a new weekly list)', () => {
  // 2026-12-19 is a Saturday (ISO weekday 6)
  it('is the first day, today included, that falls on a chosen weekday', () => {
    expect(nextWeekdayDate('2026-12-19', [1])).toBe('2026-12-21')
    expect(nextWeekdayDate('2026-12-19', [6])).toBe('2026-12-19')
    expect(nextWeekdayDate('2026-12-19', [5, 1])).toBe('2026-12-21')
    expect(nextWeekdayDate('2026-12-19', [7, 2])).toBe('2026-12-20')
  })

  it('is today while no weekday is chosen', () => {
    expect(nextWeekdayDate('2026-12-19', [])).toBe('2026-12-19')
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

describe('purchase list texts (Purchasing 15 §8.3)', () => {
  it('writes the frequency: daily, weekly in ISO order, biweekly and monthly', () => {
    // case 1
    expect(frequencyText({ frequency: 'daily', weekdays: null, month_day: null })).toBe('Diária')
    expect(frequencyText({ frequency: 'weekly', weekdays: [6, 1, 3], month_day: null })).toBe('Semanal · Seg, Qua e Sáb')
    expect(frequencyText({ frequency: 'weekly', weekdays: [7], month_day: null })).toBe('Semanal · Dom')
    expect(frequencyText({ frequency: 'weekly', weekdays: [2, 5], month_day: null })).toBe('Semanal · Ter e Sex')
    expect(frequencyText({ frequency: 'biweekly', weekdays: null, month_day: null })).toBe('Quinzenal')
    expect(frequencyText({ frequency: 'monthly', weekdays: null, month_day: 5 })).toBe('Mensal · dia 5')
  })

  it('writes the next dates, "hoje" only when the server says it is due today', () => {
    // case 2
    expect(nextDatesText({ due_today: true, next_dates: ['2026-12-19', '2026-12-21'] })).toBe('hoje, sáb 19/12 · depois seg 21/12')
    expect(nextDatesText({ due_today: false, next_dates: ['2026-12-21', '2026-12-23'] })).toBe('seg 21/12 · depois qua 23/12')
    expect(nextDatesText({ due_today: false, next_dates: ['2026-12-21'] })).toBe('seg 21/12')
    expect(nextDatesText({ due_today: false, next_dates: [] })).toBeNull()
  })

  it('writes the short next date as a calendar day, whatever the browser time zone', () => {
    // case 3: the date is read at noon UTC, so a zone west or east of UTC does not move the day
    expect(nextDateShort('2026-12-21')).toBe('seg, 21/12')
    expect(nextDateShort('2026-12-27')).toBe('dom, 27/12')
    expect(nextDateShort('2026-12-19')).toBe('sáb, 19/12')
    const original = process.env.TZ
    try {
      for (const zone of ['Pacific/Kiritimati', 'Pacific/Pago_Pago']) {
        process.env.TZ = zone
        expect(nextDateShort('2026-12-21')).toBe('seg, 21/12')
      }
    } finally {
      process.env.TZ = original
    }
  })

  it('writes the last purchase of an item in the display unit, or "Sem compras ainda"', () => {
    // case 4
    const last = { quantity_display: '9.000', unit_price: '5.2000', date: '2026-12-16T15:00:00.000Z' }
    expect(listLastPurchaseText(last, 'kg')).toBe('9 kg · 16/12')
    expect(listLastPurchaseText({ ...last, quantity_display: '2.500' }, 'l')).toBe('2,5 L · 16/12')
    expect(listLastPurchaseText(null, 'kg')).toBe('Sem compras ainda')
  })

  it('writes the supplier of an item for each source and each problem', () => {
    // case 5
    const supplier = { id: SUPPLIER_REF.id, name: 'Verde Vivo', is_active: true, primary_vendor: null }
    expect(listSupplierText(purchaseListItem({ supplier, supplier_source: 'last_purchase', problem: null }))).toEqual({ name: 'Verde Vivo', detail: 'da última compra' })
    expect(listSupplierText(purchaseListItem({ supplier, supplier_source: 'lowest_price', problem: null })).detail).toBe('menor preço vinculado')
    expect(listSupplierText(purchaseListItem({ supplier, supplier_source: 'only_link', problem: null })).detail).toBe('único fornecedor vinculado')
    expect(listSupplierText(purchaseListItem({ supplier: { ...supplier, is_active: false }, problem: 'supplier_unavailable' }))).toEqual({
      name: 'Sem fornecedor',
      detail: 'Verde Vivo está inativo',
    })
    expect(listSupplierText(purchaseListItem({ supplier, problem: 'supplier_unavailable' }))).toEqual({
      name: 'Sem fornecedor',
      detail: 'Verde Vivo não está mais vinculado',
    })
    expect(listSupplierText(purchaseListItem({ supplier: null, supplier_source: null }))).toEqual({ name: 'Sem fornecedor', detail: null })
  })

  it('writes the warning of an item: inactive item, inactive supplier, unlinked supplier, none', () => {
    // case 6
    const supplier = { id: SUPPLIER_REF.id, name: 'Verde Vivo', is_active: true, primary_vendor: null }
    expect(listProblemLabel(purchaseListItem({ problem: 'item_inactive' }))).toBe('Insumo inativo: não entra na compra')
    expect(listProblemLabel(purchaseListItem({ supplier: { ...supplier, is_active: false }, problem: 'supplier_unavailable' }))).toBe('Fornecedor inativo: entra sem fornecedor')
    expect(listProblemLabel(purchaseListItem({ supplier, problem: 'supplier_unavailable' }))).toBe('Fornecedor desvinculado: entra sem fornecedor')
    expect(listProblemLabel(purchaseListItem({ problem: null }))).toBeNull()
  })

  it('lets "Fazer compra" go while one item is not inactive, and stops when all are', () => {
    // case 7
    expect(canMakePurchase(purchaseListDetail({ items: [purchaseListItem({ problem: 'item_inactive' }), purchaseListItem({ problem: null })] }))).toBe(true)
    expect(canMakePurchase(purchaseListDetail({ items: [purchaseListItem({ problem: 'supplier_unavailable' })] }))).toBe(true)
    expect(canMakePurchase(purchaseListDetail({ items: [purchaseListItem({ problem: 'item_inactive' })] }))).toBe(false)
  })

  it('writes the last purchase made from the list, short and full, and the nouns', () => {
    expect(listLastOrderText({ ...LIST_ORDER, date: '2026-12-16T15:00:00.000Z' })).toBe('Concluída · 16/12')
    expect(listLastOrderText({ ...LIST_ORDER, date: '2026-12-16T15:00:00.000Z' }, true)).toBe('Concluída · 16/12/2026')
    expect(listLastOrderText({ ...LIST_ORDER, status: 'placed', receiving: true, date: '2026-12-18T15:00:00.000Z' })).toBe('Recebendo · 18/12')
    expect(listLastOrderText({ ...LIST_ORDER, status: 'placed', receiving: false, date: '2026-12-18T15:00:00.000Z' })).toBe('Feita · 18/12')
    expect(listsNoun(1)).toBe('lista')
    expect(listsNoun(6)).toBe('listas')
    expect(listItemMeta(purchaseListItem())).toBe('SKU SEC-01 · Secos')
    expect(listItemMeta(purchaseListItem({ item: { ...FLOUR_REF, sku: null } }))).toBe('Secos')
    expect(purchaseListRow().name).toBe('Hortifrúti da semana')
  })
})


describe('purchase list form helpers (Purchasing 16 §8.3)', () => {
  const NOW = new Date('2026-12-19T15:00:00Z')

  it('localToday is still the day before at 01:30 UTC (São Paulo)', () => {
    // case 1
    expect(localToday(new Date('2026-12-19T01:30:00Z'))).toBe('2026-12-18')
    expect(localToday(new Date('2026-12-19T03:00:00Z'))).toBe('2026-12-19')
  })

  it('previewNextDates: weekly on Mon, Wed and Sat from Saturday 19/12', () => {
    // case 2
    const calendar = { frequency: 'weekly' as const, weekdays: [1, 3, 6], monthDay: null, startsOn: '2026-12-07' }

    expect(previewNextDates(calendar, '2026-12-19')).toEqual(['2026-12-19', '2026-12-21'])
    expect(previewNextDates(calendar, '2026-12-19', 3)).toEqual(['2026-12-19', '2026-12-21', '2026-12-23'])
  })

  it('previewNextDates: biweekly counts 14 days from startsOn, monthly day 31 falls on the last day of shorter months', () => {
    // case 3
    const biweekly = { frequency: 'biweekly' as const, weekdays: [], monthDay: null, startsOn: '2026-12-07' }
    expect(previewNextDates(biweekly, '2026-12-19')).toEqual(['2026-12-21', '2027-01-04'])

    const monthly = { frequency: 'monthly' as const, weekdays: [], monthDay: 31, startsOn: '2027-01-01' }
    expect(previewNextDates(monthly, '2027-01-15')).toEqual(['2027-01-31', '2027-02-28'])
    expect(previewNextDates({ ...monthly, monthDay: 5 }, '2026-12-19')).toEqual(['2027-01-05', '2027-02-05'])
  })

  it('previewNextDates never goes before startsOn and is empty while the calendar is incomplete', () => {
    // case 4
    const daily = { frequency: 'daily' as const, weekdays: [], monthDay: null, startsOn: '2026-12-25' }
    expect(previewNextDates(daily, '2026-12-19')).toEqual(['2026-12-25', '2026-12-26'])

    expect(previewNextDates({ ...daily, frequency: 'weekly' }, '2026-12-19')).toEqual([])
    expect(previewNextDates({ ...daily, frequency: 'monthly' }, '2026-12-19')).toEqual([])
    expect(previewNextDates({ ...daily, startsOn: null }, '2026-12-19')).toEqual([])
  })

  it('listItemFromOption keeps the supplier, source, reference and last purchase of the search, with no problem', () => {
    // case 5
    const built = listItemFromOption(option(), 3)

    expect(built.item.name).toBe('Milho em lata')
    expect(built.position).toBe(3)
    expect(built.supplier).toEqual({ id: SUPPLIER_REF.id, name: SUPPLIER_REF.name, is_active: true, primary_vendor: null })
    expect(built.supplier_source).toBe('last_purchase')
    expect(built.reference_price).toBe('3.5000')
    expect(built.last_purchase).toEqual(option().last_purchase) // the search already knows the last purchase
    expect(listItemFromOption(option({ last_purchase: null }), 0).last_purchase).toBeNull()
    expect(built.problem).toBeNull()
    expect(listItemFromOption(option({ suggested_supplier: null, suggested_supplier_source: null }), 0).supplier).toBeNull()
  })

  it('toListValues builds a new list (Ativa, weekly with no day, today) and the values of a saved one', () => {
    const fresh = toListValues(null, NOW)
    expect(fresh).toMatchObject({ name: '', status: 'active', frequency: 'weekly', weekdays: [], startsOn: '2026-12-19', startsOnChanged: false, items: [] })

    const saved = toListValues(purchaseListDetail({ description: 'Texto', weekdays: [6, 1] }), NOW)
    expect(saved).toMatchObject({ name: 'Hortifrúti da semana', description: 'Texto', weekdays: [1, 6], startsOn: '2026-12-14', startsOnChanged: false })
    expect(saved.items).toHaveLength(1)
  })

  it('toCreateListBody: weekly sends the weekdays ascending, no month_day, no empty description', () => {
    // case 6
    const values = { ...toListValues(null, NOW), name: '  Hortifrúti  ', weekdays: [6, 1, 3] }

    expect(toCreateListBody({ ...values, items: [listItemFromOption(option(), 0)] })).toEqual({
      name: 'Hortifrúti',
      frequency: 'weekly',
      weekdays: [1, 3, 6],
      item_ids: [TINS_REF.id],
    })
  })

  it('toCreateListBody sends month_day only for monthly and starts_on only when it was changed', () => {
    // case 6
    const values = { ...toListValues(null, NOW), name: 'Mensal', description: ' x ', frequency: 'monthly' as const, monthDay: 5, startsOn: '2026-12-21', startsOnChanged: true }

    expect(toCreateListBody(values)).toEqual({ name: 'Mensal', description: 'x', frequency: 'monthly', month_day: 5, starts_on: '2026-12-21', item_ids: [] })
  })

  it('toUpdateListBody: only the name changed sends the token and the name', () => {
    // case 7
    const baseline = toListValues(purchaseListDetail(), NOW)

    expect(toUpdateListBody({ ...baseline, name: 'Novo nome' }, baseline, '2026-12-18T17:32:00.000Z')).toEqual({
      expected_updated_at: '2026-12-18T17:32:00.000Z',
      name: 'Novo nome',
    })
  })

  it('toUpdateListBody: weekly to monthly sends frequency, month_day and weekdays null; monthly to weekly the reverse', () => {
    // case 7
    const baseline = toListValues(purchaseListDetail(), NOW)

    expect(toUpdateListBody({ ...baseline, frequency: 'monthly', weekdays: [], monthDay: 5 }, baseline, 'T')).toEqual({
      expected_updated_at: 'T',
      frequency: 'monthly',
      month_day: 5,
      weekdays: null,
    })

    const monthly = toListValues(purchaseListDetail({ frequency: 'monthly', weekdays: null, month_day: 5 }), NOW)
    expect(toUpdateListBody({ ...monthly, frequency: 'weekly', monthDay: null, weekdays: [3, 1] }, monthly, 'T')).toEqual({
      expected_updated_at: 'T',
      frequency: 'weekly',
      weekdays: [1, 3],
      month_day: null,
    })
    expect(toUpdateListBody({ ...baseline, frequency: 'daily', weekdays: [] }, baseline, 'T')).toEqual({
      expected_updated_at: 'T',
      frequency: 'daily',
      weekdays: null,
    })
  })

  it('toUpdateListBody: starts_on only when changed, item_ids only when the items changed, status and a cleared description', () => {
    // case 7
    const baseline = toListValues(purchaseListDetail({ description: 'Texto' }), NOW)

    expect(toUpdateListBody({ ...baseline, startsOn: '2026-12-28', startsOnChanged: true }, baseline, 'T')).toEqual({ expected_updated_at: 'T', starts_on: '2026-12-28' })
    expect(toUpdateListBody({ ...baseline, status: 'inactive', description: '  ' }, baseline, 'T')).toEqual({ expected_updated_at: 'T', status: 'inactive', description: null })
    expect(toUpdateListBody({ ...baseline, weekdays: [1, 6] }, baseline, 'T')).toEqual({ expected_updated_at: 'T', weekdays: [1, 6] })
    const added = { ...baseline, items: [...baseline.items, listItemFromOption(option(), 1)] }
    expect(toUpdateListBody(added, baseline, 'T')).toEqual({ expected_updated_at: 'T', item_ids: [FLOUR_REF.id, TINS_REF.id] })
    expect(toUpdateListBody(cloneListValues(baseline), baseline, 'T')).toEqual({ expected_updated_at: 'T' })
  })

  it('countListChanges counts the fields that differ and goes back to zero with the saved value', () => {
    const baseline = toListValues(purchaseListDetail(), NOW)
    expect(countListChanges(cloneListValues(baseline), baseline)).toBe(0)
    expect(countListChanges({ ...baseline, name: 'Outro', status: 'inactive' }, baseline)).toBe(2)
    expect(countListChanges({ ...baseline, weekdays: [6, 3, 1] }, baseline)).toBe(0) // same days, any order
    expect(countListChanges({ ...baseline, items: [] }, baseline)).toBe(1)
  })

  it('toListErrors: item_ids.1 goes to the second id sent, with the alert; month_day becomes monthDay', () => {
    // case 8
    const byItem = toListErrors(new ApiError(409, 'ITEM_INACTIVE', 'Insumo inativo.', { 'item_ids.1': 'Insumo inativo.' }), ['a', 'b'])
    expect(byItem.fields).toEqual({ 'items.b': 'Insumo inativo.' })
    expect(byItem.alert).toBe('Revise os insumos marcados.')

    const field = toListErrors(new ApiError(422, 'VALIDATION_ERROR', 'Verifique.', { month_day: 'Escolha o dia do mês.', starts_on: 'Data inválida.', item_ids: 'Inclua.' }), [])
    expect(field.fields).toEqual({ monthDay: 'Escolha o dia do mês.', startsOn: 'Data inválida.', items: 'Inclua.' })
    expect(field.alert).toBeNull()
  })

  it('toListErrors: CHANGED is stale, LIMIT_REACHED is a limit with the alert, NAME_TAKEN and STARTS_IN_PAST go to their fields', () => {
    // case 8
    expect(toListErrors(new ApiError(409, 'PURCHASE_LIST_CHANGED', 'Alterada por outra pessoa.'), [])).toMatchObject({ stale: true, alert: 'Alterada por outra pessoa.' })
    expect(toListErrors(new ApiError(409, 'PURCHASE_LIST_LIMIT_REACHED', 'Limite.'), [])).toMatchObject({ limit: true, alert: 'Limite.' })
    expect(toListErrors(new ApiError(409, 'PURCHASE_LIST_NAME_TAKEN', 'Já existe.', { name: 'Já existe.' }), []).fields).toEqual({ name: 'Já existe.' })
    expect(toListErrors(new ApiError(422, 'PURCHASE_LIST_STARTS_IN_PAST', 'No passado.'), []).fields).toEqual({ startsOn: 'No passado.' })
    expect(toListErrors(new ApiError(404, 'PURCHASE_LIST_NOT_FOUND', 'x'), []).notFound).toBe(true)
    expect(toListErrors(new ApiError(500, 'INTERNAL_ERROR', 'Erro inesperado.'), []).alert).toBe('Erro inesperado.')
  })
})

describe('purchase from a list helpers (Purchasing 17 §8.2)', () => {
  it('turns a list item into a line with the supplier, reference and a blank quantity', () => {
    // case 1
    const result = lineFromListItem(purchaseListItem({ packages: [BOX] }))
    expect(result).toEqual({
      key: FLOUR_REF.id,
      item: FLOUR_REF,
      category: 'Secos',
      quantity: '',
      measure: 'unit:kg',
      supplierId: SUPPLIER_REF.id,
      supplierName: SUPPLIER_REF.name,
      referencePrice: '32.9000',
      referenceSource: 'last_purchase',
      packages: [BOX],
      stock: { balance: '6.000', projected_balance: null, daily_consumption: null, coverage_days: null },
      lastPurchase: { unit_price: '32.9000', date: '2026-12-12T13:00:00.000Z' },
      lastPurchasePrice: '32.9000',
    })
  })

  it('leaves the supplier out when it is unavailable and keeps the reference of the last purchase', () => {
    // case 2
    const result = lineFromListItem(purchaseListItem({ problem: 'supplier_unavailable' }))
    expect(result.supplierId).toBeNull()
    expect(result.supplierName).toBeNull()
    expect(result.referencePrice).toBe('32.9000')
    expect(lineFromListItem(purchaseListItem({ supplier: null, last_purchase: null })).lastPurchase).toBeNull()
  })

  it('seeds the editor: name, description, active lines in order, and counts the inactive ones left out', () => {
    // case 3
    const inactive = purchaseListItem({ id: 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbb2', position: 1, item: TINS_REF, problem: 'item_inactive' })
    const second = purchaseListItem({ id: 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbb3', position: 0, item: { ...TINS_REF, id: '99999999-9999-4999-8999-999999999999' } })
    const first = purchaseListItem({ position: 2 })
    const { values, leftOut } = draftFromList(purchaseListDetail({ description: null, items: [first, inactive, second] }))
    expect(values.name).toBe('Hortifrúti da semana')
    expect(values.description).toBe('')
    expect(values.lines.map((each) => each.key)).toEqual(['99999999-9999-4999-8999-999999999999', FLOUR_REF.id])
    expect(leftOut).toBe(1)
    expect(draftFromList(purchaseListDetail({ description: 'Toda segunda' })).values.description).toBe('Toda segunda')
  })

  it('counts the lines with a blank or zero quantity', () => {
    // case 4
    expect(blankQuantityCount([line({ quantity: '' }), line({ key: 'b', quantity: '0' }), line({ key: 'c', quantity: '0.000' }), line({ key: 'd', quantity: '1.5' })])).toBe(3)
    expect(blankQuantityCount([])).toBe(0)
  })

  it('writes a blank quantity as 0 in the unit and a typed one as before', () => {
    // case 5
    expect(quantityText(line({ quantity: '' })).blank).toBe(true)
    expect(quantityText(line({ quantity: '0' })).blank).toBe(true)
    expect(quantityText(line({ quantity: '1.5' }))).toEqual({ main: '1,5 kg', detail: null, blank: false })
  })

  it('sends source_list_id only when there is one', () => {
    // case 6
    const values = { name: ' Compra ', description: '', lines: [line({ quantity: '2' })] }
    expect(toCreateBody(values)).not.toHaveProperty('source_list_id')
    expect(toCreateBody(values, null)).not.toHaveProperty('source_list_id')
    expect(toCreateBody(values, 'list-1')).toMatchObject({ name: 'Compra', source_list_id: 'list-1' })
  })
})

describe('overview helpers (Purchasing 18 §8.3)', () => {
  const entry = (fields: Partial<PurchaseListEntry> = {}): PurchaseListEntry => ({
    id: '3c2a1b0f-6f0e-4d0a-9c7e-0a1b2c3d4e5f',
    code: 'CP-0047',
    name: 'Compra da semana',
    status: 'placed',
    receiving: false,
    created_at: '2026-12-10T12:00:00.000Z',
    created_by_name: 'Marina',
    updated_at: '2026-12-16T20:40:00.000Z',
    placed_at: '2026-12-16T12:00:00.000Z',
    completed_at: null,
    cancelled_at: null,
    estimated_total: '1234.50',
    items_count: 3,
    supplier_names: [],
    suppliers_count: 0,
    source_list: null,
    ...fields,
  })

  it('writes the origin of a purchase after its code', () => {
    // case 2
    expect(sourceListText(entry({ source_list: { id: LIST_ID, name: 'Hortifrúti da semana' } }))).toBe('CP-0047 · da lista Hortifrúti da semana')
    expect(sourceListText(entry({ source_list: { id: null, name: 'Hortifrúti da semana' } }))).toBe('CP-0047 · da lista Hortifrúti da semana')
    expect(sourceListText(entry({ code: 'CP-0046' }))).toBe('CP-0046')
  })

  it('gives the actions of each situation, with "Cancelar compra" blocked by a receipt', () => {
    // case 3
    const actions = (fields: Partial<PurchaseListEntry>) => rowActions(entry(fields)).map((each) => [each.action, each.disabled])
    expect(actions({ status: 'draft' })).toEqual([['open', false], ['discard', false]])
    expect(actions({ status: 'placed' })).toEqual([['open', false], ['receive', false], ['cancel', false]])
    expect(actions({ status: 'placed', receiving: true })).toEqual([['open', false], ['receive', false], ['cancel', true]])
    expect(rowActions(entry({ status: 'placed', receiving: true })).find((each) => each.action === 'cancel')?.hint).toBe('Cancele os recebimentos antes de cancelar a compra.')
    expect(rowActions(entry({ status: 'placed' })).find((each) => each.action === 'cancel')?.hint).toBeNull()
    expect(actions({ status: 'completed' })).toEqual([['open', false], ['analysis', false]])
    expect(actions({ status: 'cancelled' })).toEqual([['open', false]])
  })

  it('marks an inactive supplier in the filter', () => {
    // case 4
    expect(supplierOptionText({ name: 'Ceasa Central', is_active: true })).toBe('Ceasa Central')
    expect(supplierOptionText({ name: 'Ceasa Central', is_active: false })).toBe('Ceasa Central (inativo)')
  })
})

// Purchasing 19: price analysis texts
import {
  analysisItemMeta,
  analysisItemsNoun,
  analysisOrderLines,
  analysisQuantityText,
  comparedLinesCount,
  impactTone,
  paidShareText,
  priceEffectText,
  restText,
  signedMoney,
  signedPercent,
  signedUnitMoney,
  unitMoneyText,
} from './utils'
import { ANALYSIS_ORDER_1, ANALYSIS_ORDER_2, ANALYSIS_TOTALS, analysisLine, ARUGULA, CARROT, CHEESE, POTATO, priceAnalysis, TOMATO } from './purchase.fixtures'

describe('price analysis texts (Purchasing 19 §8.3)', () => {
  it('signs the money with a real minus', () => {
    // case 1
    expect(signedMoney('19.70')).toBe('+R$ 19,70')
    expect(signedMoney('-25.00')).toBe('−R$ 25,00')
    expect(signedMoney('0.00')).toBe('R$ 0,00')
    expect(signedMoney('-0.00')).toBe('R$ 0,00')
  })

  it('signs the percent and picks the tone', () => {
    // case 2
    expect(signedPercent('7.7')).toBe('+7,7%')
    expect(signedPercent('-6.3')).toBe('−6,3%')
    expect(signedPercent('0.0')).toBe('0,0%')
    expect(signedPercent(null)).toBeNull()
    expect(impactTone('3.60')).toBe('danger')
    expect(impactTone('-1.50')).toBe('success')
    expect(impactTone('0.00')).toBe('neutral')
    expect(impactTone(null)).toBe('neutral')
  })

  it('writes the paid share and drops it without an estimate', () => {
    // case 3
    expect(paidShareText(ANALYSIS_TOTALS)).toBe('Pago R$ 255,70 · 108,3% do estimado')
    expect(paidShareText({ ...ANALYSIS_TOTALS, estimated_total: '0.00' })).toBeNull()
  })

  it('writes the price effect of the purchase', () => {
    // case 4
    expect(priceEffectText(ANALYSIS_TOTALS, 5, 'purchase')).toBe('Os preços subiram R$ 2,70 (+1,3%) nos 5 insumos comparados.')
    expect(priceEffectText({ ...ANALYSIS_TOTALS, price_impact: '-2.70', price_impact_percent: '-1.3' }, 5, 'purchase')).toBe(
      'Os preços baixaram R$ 2,70 (−1,3%) nos 5 insumos comparados.',
    )
    expect(priceEffectText({ ...ANALYSIS_TOTALS, price_impact: '0.00', price_impact_percent: '0.0' }, 3, 'purchase')).toBe(
      'Os preços ficaram iguais nos 3 insumos comparados.',
    )
    expect(priceEffectText({ ...ANALYSIS_TOTALS, price_impact: '0.00', price_impact_percent: null }, 0, 'purchase')).toBe(
      'Nenhum insumo tinha preço de referência para comparar.',
    )
    expect(priceEffectText(ANALYSIS_TOTALS, 1, 'purchase')).toBe('Os preços subiram R$ 2,70 (+1,3%) no 1 insumo comparado.')
  })

  it('writes the price effect of an order', () => {
    // case 5
    expect(priceEffectText(ANALYSIS_ORDER_1, 2, 'order')).toBe('Os preços subiram R$ 2,10 (+3,0%) neste Pedido')
    expect(priceEffectText({ ...ANALYSIS_ORDER_1, price_impact_percent: null }, 2, 'order')).toBe('Os preços subiram R$ 2,10 neste Pedido')
    expect(priceEffectText({ ...ANALYSIS_ORDER_1, price_impact: '-2.10', price_impact_percent: '-3.0' }, 2, 'order')).toBe(
      'Os preços baixaram R$ 2,10 (−3,0%) neste Pedido',
    )
    expect(priceEffectText({ ...ANALYSIS_ORDER_1, price_impact: '0.00', price_impact_percent: null }, 0, 'order')).toBe(
      'Nenhum insumo comparado neste Pedido.',
    )
  })

  it('names the items of the rest of the difference', () => {
    // case 6
    expect(restText(priceAnalysis())).toBe(
      'O resto da diferença (R$ 17,00) não é preço: +R$ 42,00 de Batata asterix, que não tinha preço de referência, e −R$ 25,00 de Rúcula, que não veio.',
    )
  })

  it('groups more than two items and writes the quantity effect', () => {
    // case 7
    const noReference = (n: number) =>
      analysisLine({ purchase_item_id: `00000000-0000-4000-8000-00000000${n}000`.slice(0, 36), reference_price: null, price_impact: null, paid_total: '10.00', item: { ...POTATO.item, name: `Insumo ${n}` } })
    const three = priceAnalysis({
      totals: { ...ANALYSIS_TOTALS, difference: '32.70', without_reference_paid: '30.00', not_received_estimated: '0.00' },
      items: [TOMATO, noReference(1), noReference(2), noReference(3)],
    })
    expect(restText(three)).toBe('O resto da diferença (R$ 30,00) não é preço: +R$ 30,00 de 3 insumos sem preço de referência.')
    const quantity = priceAnalysis({
      totals: { ...ANALYSIS_TOTALS, difference: '-13.75', price_impact: '2.70', without_reference_paid: '0.00', not_received_estimated: '0.00', quantity_effect: '-16.45' },
      items: [TOMATO],
    })
    expect(restText(quantity)).toBe('O resto da diferença (−R$ 16,45) não é preço: −R$ 16,45 porque chegou menos do que o pedido.')
    const more = priceAnalysis({
      totals: { ...ANALYSIS_TOTALS, difference: '5.20', price_impact: '0.00', without_reference_paid: '0.00', not_received_estimated: '0.00', quantity_effect: '5.20' },
      items: [TOMATO],
    })
    expect(restText(more)).toBe('O resto da diferença (R$ 5,20) não é preço: +R$ 5,20 porque chegou mais do que o pedido.')
    const lost = priceAnalysis({
      totals: { ...ANALYSIS_TOTALS, difference: '-50.00', price_impact: '0.00', without_reference_paid: '0.00', not_received_estimated: '50.00' },
      items: [ARUGULA, { ...ARUGULA, purchase_item_id: '00000000-0000-4000-8000-000000009999', item: { ...ARUGULA.item, name: 'Alface' }, estimated_total: '10.00' }, { ...ARUGULA, purchase_item_id: '00000000-0000-4000-8000-000000009998', item: { ...ARUGULA.item, name: 'Salsa' }, estimated_total: '15.00' }],
    })
    expect(restText(lost)).toBe('O resto da diferença (−R$ 50,00) não é preço: −R$ 50,00 de 3 insumos que não vieram.')
  })

  it('has no rest when the difference is only the price', () => {
    // case 8
    const only = priceAnalysis({
      totals: { ...ANALYSIS_TOTALS, difference: '2.70', without_reference_paid: '0.00', not_received_estimated: '0.00' },
    })
    expect(restText(only)).toBeNull()
    // a rest that no line explains is not written as an empty sentence
    expect(restText(priceAnalysis({ items: [TOMATO] , totals: { ...ANALYSIS_TOTALS, without_reference_paid: '0.00', not_received_estimated: '0.00' } }))).toBeNull()
  })

  it('picks the lines of an order, received first and the ones that did not come last', () => {
    // case 9
    const analysis = priceAnalysis()
    expect(analysisOrderLines(analysis, ANALYSIS_ORDER_1).map((each) => each.item.name)).toEqual(['Tomate italiano', 'Batata asterix', 'Cenoura', 'Rúcula'])
    expect(analysisOrderLines(analysis, ANALYSIS_ORDER_2).map((each) => each.item.name)).toEqual(['Queijo muçarela'])
    const reordered = priceAnalysis({ items: [ARUGULA, CARROT, CHEESE, TOMATO] })
    expect(analysisOrderLines(reordered, ANALYSIS_ORDER_1).map((each) => each.item.name)).toEqual(['Tomate italiano', 'Cenoura', 'Rúcula'])
    const free = analysisLine({ supplier: null, item: { ...CARROT.item, name: 'Sal' } })
    const withFree = priceAnalysis({ orders: [{ ...ANALYSIS_ORDER_1, supplier: null }], items: [TOMATO, free] })
    expect(analysisOrderLines(withFree, withFree.orders[0]!).map((each) => each.item.name)).toEqual(['Sal'])
  })

  it('counts the compared lines and writes quantities and unit prices', () => {
    expect(comparedLinesCount([TOMATO, POTATO, CARROT, ARUGULA])).toBe(2)
    expect(analysisItemMeta({ sku: 'H-008' })).toBe('SKU H-008')
    expect(analysisItemMeta({ sku: null })).toBeNull()
    expect(analysisItemsNoun(1)).toBe('1 insumo')
    expect(analysisItemsNoun(4)).toBe('4 insumos')
    expect(analysisQuantityText('9.000', 'kg')).toBe('9 kg')
    expect(unitMoneyText('5.2000', 'kg')).toBe('R$ 5,20/kg')
    expect(signedUnitMoney('0.4000', 'kg')).toBe('+R$ 0,40/kg')
    expect(signedUnitMoney('-0.3000', 'l')).toBe('−R$ 0,30/L')
  })
})
