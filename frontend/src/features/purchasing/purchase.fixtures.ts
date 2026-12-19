// Fictitious data of the purchase screens, shared by their tests (Purchasing 06). Never imported by production code.
import type { Delivery, DraftLine, ItemSupplier, Purchase, PurchaseItem, Receipt, SupplierOrder, PurchaseItemOption, Recommendation, Recommendations } from './types'

export const FLOUR_REF = { id: '11111111-1111-4111-8111-111111111111', name: 'Farinha de trigo', sku: 'SEC-01', unit: 'kg', base_unit: 'g' } as const
export const TINS_REF = { id: '22222222-2222-4222-8222-222222222222', name: 'Milho em lata', sku: null, unit: 'un', base_unit: 'un' } as const
export const SUPPLIER_REF = { id: '33333333-3333-4333-8333-333333333333', name: 'Alvorada' } as const
export const BOX = { id: '44444444-4444-4444-8444-444444444444', name: 'cx 12 un', factor: '12.0000' } as const

export const STOCK = { balance: '6.000', projected_balance: '4.000', daily_consumption: '1.000', coverage_days: '4.0' }

export function item(fields: Partial<PurchaseItem> = {}): PurchaseItem {
  return {
    id: '55555555-5555-4555-8555-555555555555',
    position: 0,
    item: FLOUR_REF,
    quantity: '2.000',
    unit: 'kg',
    package: null,
    quantity_display: '2.000',
    supplier: SUPPLIER_REF,
    reference_price: '32.9000',
    reference_source: 'supplier',
    estimated_total: '65.80',
    status: 'pending',
    cancelled_at: null,
    cancelled_by_name: null,
    cancel_reason: null,
    category: 'Secos',
    stock: STOCK,
    last_purchase: { unit_price: '30.0000', date: '2026-12-09T12:00:00.000Z' },
    packages: [],
    receipt: null,
    receipts: [],
    received_quantity_display: null,
    difference_display: null,
    missed_delivery: null,
    ...fields,
  }
}

export function purchase(fields: Partial<Purchase> = {}): Purchase {
  return {
    id: '66666666-6666-4666-8666-666666666666',
    code: 'CP-0043',
    name: 'Compra da semana',
    description: null,
    status: 'draft',
    receiving: false,
    created_at: '2026-12-18T14:00:00.000Z',
    created_by_name: 'Marina Lopes',
    updated_at: '2026-12-18T17:32:00.000Z',
    placed_at: null,
    placed_by_name: null,
    completed_at: null,
    cancelled_at: null,
    cancelled_by_name: null,
    cancel_reason: null,
    estimated_total: '65.80',
    items_without_price: 0,
    received_total: '0.00',
    active_receipts: 0,
    items: [item()],
    orders: [],
    ...fields,
  }
}

export function line(fields: Partial<DraftLine> = {}): DraftLine {
  return {
    key: FLOUR_REF.id,
    item: FLOUR_REF,
    category: 'Secos',
    quantity: '2',
    measure: 'unit:kg',
    supplierId: SUPPLIER_REF.id,
    supplierName: SUPPLIER_REF.name,
    referencePrice: '32.9000',
    referenceSource: 'supplier',
    packages: [],
    stock: STOCK,
    lastPurchase: { unit_price: '30.0000', date: '2026-12-09T12:00:00.000Z' },
    lastPurchasePrice: '30.0000',
    ...fields,
  }
}

export function option(fields: Partial<PurchaseItemOption> = {}): PurchaseItemOption {
  return {
    item: TINS_REF,
    category: 'Enlatados',
    balance: '12.000',
    packages: [BOX],
    suggested_supplier: SUPPLIER_REF,
    suggested_supplier_source: 'last_purchase',
    reference_price: '3.5000',
    reference_source: 'supplier',
    last_purchase_price: '3.2000',
    ...fields,
  }
}

export function itemSupplier(fields: Partial<ItemSupplier> = {}): ItemSupplier {
  return {
    supplier: { ...SUPPLIER_REF, is_active: true },
    primary_vendor_name: 'José Santos',
    unit: 'kg',
    price: '32.9000',
    price_updated_at: '2026-12-10T12:00:00.000Z',
    price_source: 'manual',
    linked_at: '2026-12-01T12:00:00.000Z',
    ...fields,
  }
}

export const GENERATED_AT = '2026-12-18T12:00:00.000Z'

export function recommendation(index = 1, fields: Partial<Recommendation> = {}): Recommendation {
  return {
    item: { id: `aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa${index}`, name: `Insumo ${index}`, sku: `INS-0${index}`, unit: 'kg', base_unit: 'g' },
    category: 'Secos',
    balance: '12.500',
    projected_balance: '12.500',
    daily_consumption: '3.700',
    coverage_days: '2.6',
    min_stock: '5.000',
    max_stock: null,
    reasons: ['coverage'],
    suggested_supplier: SUPPLIER_REF,
    suggested_supplier_source: 'last_purchase',
    window: { start: '2026-12-01T12:00:00.000Z', end: '2026-12-15T12:00:00.000Z', days: '14.0000', cycles: 2, last_count_code: 'CT-0042' },
    ...fields,
  }
}

export function recommendations(count = 6, fields: Partial<Recommendations> = {}): Recommendations {
  return {
    generated_at: GENERATED_AT,
    window_min_days: 14,
    target_days: 7,
    consumption_base: 'ready',
    total: count,
    items: Array.from({ length: count }, (_, index) => recommendation(index + 1)),
    ...fields,
  }
}

// --- A placed purchase being received (Purchasing 08) ---------------------------------------------

const ref = (n: number, name: string, sku: string | null, unit: 'kg' | 'un' = 'kg') =>
  ({ id: `bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbb${n}`, name, sku, unit, base_unit: unit === 'kg' ? 'g' : 'un' }) as const

export const ORDER_ITEMS = {
  flour: ref(1, 'Farinha de trigo', 'SEC-01'),
  corn: ref(2, 'Milho em lata', 'H-012', 'un'),
  tomato: ref(3, 'Tomate', 'HF-03'),
  salt: ref(4, 'Sal refinado', null),
  milk: ref(5, 'Leite integral', 'LT-01', 'un'),
} as const

export const HORTA_REF = { id: '99999999-9999-4999-8999-999999999991', name: 'Horta Verde' } as const
export const SOL_REF = { id: '99999999-9999-4999-8999-999999999992', name: 'Laticínios Sol' } as const

export const DELIVERY_1: Delivery = {
  id: 'dddddddd-dddd-4ddd-8ddd-ddddddddddd1',
  received_at: '2026-12-18T17:40:00.000Z',
  received_by_name: 'Marina Lopes',
  created_at: '2026-12-18T17:41:00.000Z',
  received_count: 1,
  received_total: '302.40',
}
export const DELIVERY_2: Delivery = {
  id: 'dddddddd-dddd-4ddd-8ddd-ddddddddddd2',
  received_at: '2026-12-17T12:10:00.000Z',
  received_by_name: 'Marina Lopes',
  created_at: '2026-12-17T12:11:00.000Z',
  received_count: 1,
  received_total: '40.00',
}

function receipt(deliveryId: string, fields: Partial<Receipt> = {}): Receipt {
  return {
    id: 'eeeeeeee-eeee-4eee-8eee-eeeeeeeeeee1',
    delivery_id: deliveryId,
    status: 'active',
    movement: { id: 'ffffffff-ffff-4fff-8fff-fffffffffff1', code: 'MV-FFFFFFF1' },
    quantity: '8.000',
    unit: 'kg',
    package: null,
    quantity_display: '8.000',
    total_value: '302.40',
    unit_price: '37.8000',
    supplier: SUPPLIER_REF,
    received_at: DELIVERY_1.received_at,
    received_by_name: 'Marina Lopes',
    created_at: DELIVERY_1.created_at,
    reversed_at: null,
    reversed_by_name: null,
    reversal_reason: null,
    reversal_movement: null,
    replaces_receipt_id: null,
    ...fields,
  }
}

function placedLine(position: number, ref: PurchaseItem['item'], supplier: PurchaseItem['supplier'], fields: Partial<PurchaseItem> = {}): PurchaseItem {
  return item({
    id: `cccccccc-cccc-4ccc-8ccc-ccccccccccc${position + 1}`,
    position,
    item: ref,
    quantity: '8.000',
    unit: ref.unit,
    quantity_display: '8.000',
    supplier,
    reference_price: '37.8000',
    estimated_total: '302.40',
    category: null,
    stock: null,
    last_purchase: null,
    packages: null,
    ...fields,
  })
}

/** Alvorada: flour received in a delivery, corn did not come; Horta: tomato waiting; no supplier: salt; Sol: milk delivered. */
export function placedPurchase(fields: Partial<Purchase> = {}): Purchase {
  const flourReceipt = receipt(DELIVERY_1.id)
  const milkReceipt = receipt(DELIVERY_2.id, {
    id: 'eeeeeeee-eeee-4eee-8eee-eeeeeeeeeee2',
    quantity: '10.000',
    unit: 'un',
    quantity_display: '10.000',
    total_value: '40.00',
    unit_price: '4.0000',
    supplier: SOL_REF,
    received_at: DELIVERY_2.received_at,
  })
  const items = [
    placedLine(0, ORDER_ITEMS.flour, SUPPLIER_REF, { status: 'received', receipt: flourReceipt, receipts: [flourReceipt], received_quantity_display: '8.000', difference_display: '0.000' }),
    placedLine(1, ORDER_ITEMS.corn, SUPPLIER_REF, { quantity: '24.000', quantity_display: '24.000', unit: 'un', estimated_total: '84.00', reference_price: '3.5000', missed_delivery: { id: DELIVERY_1.id, received_at: DELIVERY_1.received_at } }),
    placedLine(2, ORDER_ITEMS.tomato, HORTA_REF, { quantity: '5.000', quantity_display: '5.000', estimated_total: '35.00', reference_price: '7.0000' }),
    placedLine(3, ORDER_ITEMS.salt, null, { quantity: '2.000', quantity_display: '2.000', estimated_total: null, reference_price: null, reference_source: null }),
    placedLine(4, ORDER_ITEMS.milk, SOL_REF, { status: 'received', quantity: '10.000', unit: 'un', quantity_display: '10.000', receipt: milkReceipt, receipts: [milkReceipt], received_quantity_display: '10.000', difference_display: '0.000' }),
  ]
  const order = (supplier: SupplierOrder['supplier'], status: SupplierOrder['status'], indexes: number[], pending: number, deliveries: Delivery[], fields: Partial<SupplierOrder> = {}): SupplierOrder => ({
    supplier,
    status,
    item_ids: indexes.map((index) => items[index]!.id),
    items_count: indexes.length,
    pending_count: pending,
    estimated_total: '0.00',
    received_total: deliveries.reduce((sum, each) => sum + Number(each.received_total), 0).toFixed(2),
    deliveries,
    ...fields,
  })
  const vendor = { name: 'José Santos', phone: '11987654321' }
  return purchase({
    status: 'placed',
    receiving: true,
    placed_at: '2026-12-16T20:40:00.000Z',
    placed_by_name: 'Marina Lopes',
    received_total: '342.40',
    active_receipts: 2,
    estimated_total: '423.40',
    items,
    orders: [
      order({ ...SOL_REF, is_active: true, primary_vendor: null }, 'delivered', [4], 0, [DELIVERY_2]),
      order(null, 'awaiting', [3], 1, []),
      order({ ...HORTA_REF, is_active: true, primary_vendor: null }, 'awaiting', [2], 1, []),
      order({ ...SUPPLIER_REF, is_active: true, primary_vendor: vendor }, 'partial', [0, 1], 1, [DELIVERY_1]),
    ],
    ...fields,
  })
}

// --- Closing and adjusting (Purchasing 09) ---------------------------------------------------------------

/** "Concluir compra" cancelled corn, tomato and salt: Alvorada keeps its delivery, the others are cancelled. */
export function closedPurchase(fields: Partial<Purchase> = {}): Purchase {
  const base = placedPurchase()
  const cancelledItem = (each: PurchaseItem): PurchaseItem => ({
    ...each,
    status: 'cancelled',
    cancelled_at: '2026-12-19T12:00:00.000Z',
    cancelled_by_name: 'Marina Lopes',
    cancel_reason: 'Fornecedor sem estoque',
    missed_delivery: null,
  })
  const items = base.items.map((each, index) => (index >= 1 && index <= 3 ? cancelledItem(each) : each))
  const [sol, none, horta, alvorada] = base.orders as [SupplierOrder, SupplierOrder, SupplierOrder, SupplierOrder]
  return {
    ...base,
    status: 'completed',
    receiving: false,
    completed_at: '2026-12-19T12:00:00.000Z',
    items,
    orders: [
      sol,
      { ...none, status: 'cancelled', pending_count: 0 },
      { ...horta, status: 'cancelled', pending_count: 0 },
      { ...alvorada, status: 'delivered', pending_count: 0 },
    ],
    ...fields,
  }
}

/** Cancelled without any receipt. */
export function cancelledPurchase(fields: Partial<Purchase> = {}): Purchase {
  const base = placedPurchase()
  const items = base.items.map((each) => ({
    ...each,
    status: 'cancelled' as const,
    receipt: null,
    receipts: [],
    received_quantity_display: null,
    difference_display: null,
    missed_delivery: null,
    cancel_reason: 'Comprada por engano',
  }))
  return {
    ...base,
    status: 'cancelled',
    receiving: false,
    cancelled_at: '2026-12-19T13:00:00.000Z',
    cancelled_by_name: 'Marina Lopes',
    cancel_reason: 'Comprada por engano',
    received_total: '0.00',
    active_receipts: 0,
    items,
    orders: base.orders.map((order) => ({ ...order, status: 'cancelled' as const, pending_count: 0, deliveries: [], received_total: '0.00' })),
    ...fields,
  }
}

/** The flour line of the placed purchase after a correction: 8 kg for R$ 302,40 became 7 kg for R$ 280,00. */
export function correctedFlour(): PurchaseItem {
  const old = placedPurchase().items[0]!
  const before = { ...old.receipt!, status: 'reversed' as const, reversed_at: '2026-12-19T12:00:00.000Z', reversed_by_name: 'Marina Lopes', reversal_reason: 'Valor digitado errado' }
  const after = {
    ...old.receipt!,
    id: 'eeeeeeee-eeee-4eee-8eee-eeeeeeeeeee9',
    quantity: '7.000',
    quantity_display: '7.000',
    total_value: '280.00',
    unit_price: '40.0000',
    created_at: '2026-12-19T12:00:00.000Z',
    replaces_receipt_id: before.id,
  }
  return { ...old, receipt: after, receipts: [before, after], received_quantity_display: '7.000' }
}

/** The flour line after "Cancelar recebimento": cancelled, with a reversed receipt. */
export function reversedFlour(): PurchaseItem {
  const old = placedPurchase().items[0]!
  const before = { ...old.receipt!, status: 'reversed' as const, reversed_at: '2026-12-19T12:00:00.000Z', reversed_by_name: 'Marina Lopes', reversal_reason: 'Entrega recusada na conferência' }
  return { ...old, status: 'cancelled', receipt: null, receipts: [before], cancel_reason: 'Entrega recusada na conferência', received_quantity_display: null, difference_display: null }
}
