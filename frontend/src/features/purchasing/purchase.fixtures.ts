// Fictitious data of the purchase screens, shared by their tests (Purchasing 06). Never imported by production code.
import type { DraftLine, ItemSupplier, Purchase, PurchaseItem, PurchaseItemOption, Recommendation, Recommendations } from './types'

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
