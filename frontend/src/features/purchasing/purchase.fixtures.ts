// Fictitious data of the purchase screens, shared by their tests (Purchasing 06). Never imported by production code.
import type {
  Delivery,
  DraftLine,
  ItemSupplier,
  Purchase,
  PurchaseItem,
  PurchaseListDetail,
  PurchaseListItem,
  PriceAnalysis,
  PriceAnalysisLine,
  PriceAnalysisOrder,
  PriceAnalysisTotals,
  PurchaseListRow,
  Receipt,
  SupplierOrder,
  PurchaseItemOption,
  Recommendation,
  Recommendations,
} from './types'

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
    source_list: null,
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
    last_purchase: { quantity_display: '6.000', unit_price: '3.2000', date: '2026-12-12T13:00:00.000Z' },
    projected_balance: null,
    daily_consumption: null,
    coverage_days: null,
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

// Purchase lists (Purchasing 14 to 19): the responses of Purchasing 10 §5 with the Revision 2
export const LIST_ID = 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa1'
export const LIST_ORDER = {
  id: '66666666-6666-4666-8666-666666666641',
  code: 'CP-0041',
  status: 'completed' as const,
  receiving: false,
  date: '2026-12-12T13:00:00.000Z',
}

export function purchaseListRow(fields: Partial<PurchaseListRow> = {}): PurchaseListRow {
  return {
    id: LIST_ID,
    name: 'Hortifrúti da semana',
    frequency: 'weekly',
    weekdays: [1, 3, 6],
    month_day: null,
    status: 'active',
    next_dates: ['2026-12-21', '2026-12-23'],
    due_today: false,
    items_count: 2,
    last_purchase: LIST_ORDER,
    supplier_names: ['Horta Verde', 'Alvorada'],
    suppliers_count: 2,
    updated_at: '2026-12-18T17:32:00.000Z',
    ...fields,
  }
}

export function purchaseListItem(fields: Partial<PurchaseListItem> = {}): PurchaseListItem {
  return {
    id: 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbb1',
    position: 0,
    item: FLOUR_REF,
    category: 'Secos',
    balance: '6.000',
    packages: [],
    supplier: { id: SUPPLIER_REF.id, name: SUPPLIER_REF.name, is_active: true, primary_vendor: { name: 'Mariana Souza', phone: '11987654321' } },
    supplier_source: 'last_purchase',
    reference_price: '32.9000',
    reference_source: 'last_purchase',
    last_purchase: { quantity_display: '10.000', unit_price: '32.9000', date: '2026-12-12T13:00:00.000Z' },
    problem: null,
    projected_balance: null,
    daily_consumption: null,
    coverage_days: null,
    ...fields,
  }
}

export function purchaseListDetail(fields: Partial<PurchaseListDetail> = {}): PurchaseListDetail {
  return {
    id: LIST_ID,
    name: 'Hortifrúti da semana',
    description: null,
    frequency: 'weekly',
    weekdays: [1, 3, 6],
    month_day: null,
    starts_on: '2026-12-14',
    timezone: 'America/Sao_Paulo',
    status: 'active',
    next_dates: ['2026-12-21', '2026-12-23'],
    due_today: false,
    items_count: 1,
    items_with_problem: 0,
    last_purchase: LIST_ORDER,
    created_at: '2026-12-10T14:00:00.000Z',
    created_by_name: 'Marina Lopes',
    updated_at: '2026-12-18T17:32:00.000Z',
    updated_by_name: 'Marina Lopes',
    items: [purchaseListItem()],
    ...fields,
  }
}

// Price analysis (Purchasing 19): the numbers of the Figma frame "Compra 07"

const uuid = (n: number): string => `00000000-0000-4000-8000-${String(n).padStart(12, '0')}`
export const ANALYSIS_PURCHASE_ID = uuid(900)
export const ORDER_1_SUPPLIER = { id: uuid(901), name: 'Hortifrúti Boa Safra' }
export const ORDER_2_SUPPLIER = { id: uuid(902), name: 'Laticínios Vale' }

export const ANALYSIS_TOTALS: PriceAnalysisTotals = {
  estimated_total: '236.00',
  paid_total: '255.70',
  difference: '19.70',
  compared_estimated: '212.00',
  compared_paid: '214.70',
  price_impact: '2.70',
  price_impact_percent: '1.3',
  quantity_effect: '0.00',
  without_reference_paid: '42.00',
  not_received_estimated: '25.00',
}

export function analysisLine(fields: Partial<PriceAnalysisLine> = {}): PriceAnalysisLine {
  return {
    purchase_item_id: uuid(1000),
    position: 0,
    item: { id: uuid(2000), name: 'Tomate italiano', sku: 'H-008', unit: 'kg', base_unit: 'g' },
    supplier: ORDER_1_SUPPLIER,
    status: 'received',
    cancel_reason: null,
    ordered_quantity_display: '9.000',
    received_quantity_display: '9.000',
    received_at: '2026-12-14T10:00:00-03:00',
    received_without_supplier: false,
    corrected: false,
    reference_price: '5.2000',
    reference_source: 'supplier',
    paid_unit_price: '5.6000',
    unit_difference: '0.4000',
    unit_difference_percent: '7.7',
    estimated_total: '46.80',
    estimated_for_received: '46.80',
    paid_total: '50.40',
    price_impact: '3.60',
    ...fields,
  }
}

export const TOMATO = analysisLine()
export const POTATO = analysisLine({
  purchase_item_id: uuid(1001),
  position: 1,
  item: { id: uuid(2001), name: 'Batata asterix', sku: 'H-011', unit: 'kg', base_unit: 'g' },
  ordered_quantity_display: '10.000',
  received_quantity_display: '10.000',
  reference_price: null,
  reference_source: null,
  paid_unit_price: '4.2000',
  unit_difference: null,
  unit_difference_percent: null,
  estimated_total: null,
  estimated_for_received: null,
  paid_total: '42.00',
  price_impact: null,
})
export const CARROT = analysisLine({
  purchase_item_id: uuid(1002),
  position: 2,
  item: { id: uuid(2002), name: 'Cenoura', sku: 'H-003', unit: 'kg', base_unit: 'g' },
  ordered_quantity_display: '5.000',
  received_quantity_display: '5.000',
  reference_price: '3.0000',
  paid_unit_price: '2.7000',
  unit_difference: '-0.3000',
  unit_difference_percent: '-10.0',
  estimated_total: '15.00',
  estimated_for_received: '15.00',
  paid_total: '13.50',
  price_impact: '-1.50',
})
export const ARUGULA = analysisLine({
  purchase_item_id: uuid(1003),
  position: 3,
  item: { id: uuid(2003), name: 'Rúcula', sku: 'H-020', unit: 'kg', base_unit: 'g' },
  status: 'cancelled',
  cancel_reason: 'Fornecedor sem estoque na semana',
  ordered_quantity_display: '10.000',
  received_quantity_display: null,
  received_at: null,
  reference_price: '2.5000',
  paid_unit_price: null,
  unit_difference: null,
  unit_difference_percent: null,
  estimated_total: '25.00',
  estimated_for_received: null,
  paid_total: null,
  price_impact: null,
})
export const CHEESE = analysisLine({
  purchase_item_id: uuid(1004),
  position: 4,
  item: { id: uuid(2004), name: 'Queijo muçarela', sku: 'L-002', unit: 'kg', base_unit: 'g' },
  supplier: ORDER_2_SUPPLIER,
  ordered_quantity_display: '3.000',
  received_quantity_display: '3.000',
  reference_price: '12.0000',
  paid_unit_price: '12.2000',
  unit_difference: '0.2000',
  unit_difference_percent: '1.7',
  estimated_total: '36.00',
  estimated_for_received: '36.00',
  paid_total: '36.60',
  price_impact: '0.60',
})

export const ANALYSIS_ORDER_1: PriceAnalysisOrder = {
  supplier: ORDER_1_SUPPLIER,
  estimated_total: '95.80',
  paid_total: '114.90',
  difference: '19.10',
  compared_estimated: '61.80',
  compared_paid: '63.90',
  price_impact: '2.10',
  price_impact_percent: '3.0',
  quantity_effect: '0.00',
  without_reference_paid: '42.00',
  not_received_estimated: '25.00',
}
export const ANALYSIS_ORDER_2: PriceAnalysisOrder = {
  supplier: ORDER_2_SUPPLIER,
  estimated_total: '140.20',
  paid_total: '140.80',
  difference: '0.60',
  compared_estimated: '36.00',
  compared_paid: '36.60',
  price_impact: '0.60',
  price_impact_percent: '1.7',
  quantity_effect: '0.00',
  without_reference_paid: '0.00',
  not_received_estimated: '0.00',
}

export function priceAnalysis(fields: Partial<PriceAnalysis> = {}): PriceAnalysis {
  return {
    purchase_id: ANALYSIS_PURCHASE_ID,
    code: 'CP-0041',
    name: 'Compra da semana',
    placed_at: '2026-12-12T09:10:00-03:00',
    completed_at: '2026-12-16T11:00:00-03:00',
    totals: ANALYSIS_TOTALS,
    items_count: 6,
    compared_count: 5,
    without_reference_count: 1,
    cancelled_count: 1,
    corrected_count: 0,
    orders: [ANALYSIS_ORDER_1, ANALYSIS_ORDER_2],
    items: [TOMATO, POTATO, CARROT, ARUGULA, CHEESE],
    ...fields,
  }
}
