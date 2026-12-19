import { formatDecimal } from '@/shared/utils/decimal'
import { formatPhone, normalizePhone } from '@/shared/utils/phone'

import { PRICE_SOURCE_LABELS, UNIT_LABELS } from './constants'

import type {
  CreateSupplierPayload,
  ItemsBlockIndex,
  PurchaseListEntry,
  PendingItemChanges,
  Supplier,
  SupplierItem,
  SupplierItemRef,
  SupplierEditValues,
  SupplierFormValues,
  SupplierItemsBlock,
  UpdateSupplierPayload,
  VendorFormRow,
  VendorPayload,
} from './types'

const DATE = new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: '2-digit', year: 'numeric' })

const DATE_TIME = new Intl.DateTimeFormat('pt-BR', {
  day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit',
}) // fmt: skip

/** "compra" or "compras" in the range of the table footer. */
export function purchasesNoun(count: number): string {
  return count === 1 ? 'compra' : 'compras'
}

/** "rascunho" or "rascunhos" in the range of the table footer. */
export function draftsNoun(count: number): string {
  return count === 1 ? 'rascunho' : 'rascunhos'
}

/** "16/12/2026 às 17:40", in the browser time zone. */
export function formatDateTime(iso: string): string {
  const [date, time] = DATE_TIME.format(new Date(iso)).split(', ')
  return `${date} às ${time}`
}

/** The key of the status badge: a placed purchase with something received is "receiving" (decision 12). */
export function purchaseStatusKey(entry: { status: PurchaseListEntry['status']; receiving: boolean }) {
  return entry.status === 'placed' && entry.receiving ? ('receiving' as const) : entry.status
}

/** "Feita em 16/12/2026", "Concluída em …" or "Cancelada em …": the date of the fact of each status. */
export function purchaseDateText(entry: PurchaseListEntry): string {
  if (entry.status === 'completed' && entry.completed_at) return `Concluída em ${formatDate(entry.completed_at)}`
  if (entry.status === 'cancelled' && entry.cancelled_at) return `Cancelada em ${formatDate(entry.cancelled_at)}`
  if (entry.placed_at) return `Feita em ${formatDate(entry.placed_at)}`
  return `Criada em ${formatDate(entry.created_at)}`
}

/** "A, B, C +2" (the API sends up to 3 names), or "Sem fornecedor" without any. */
export function supplierNamesText(names: string[], count: number): string {
  if (count === 0 || names.length === 0) return 'Sem fornecedor'
  const extra = count - names.length
  return extra > 0 ? `${names.join(', ')} +${extra}` : names.join(', ')
}

/** "fornecedor" or "fornecedores" in the range of the table footer. */
export function suppliersNoun(count: number): string {
  return count === 1 ? 'fornecedor' : 'fornecedores'
}

/** "Sem vendedores", "1 vendedor" or "N vendedores". */
export function vendorCountText(count: number): string {
  if (count === 0) return 'Sem vendedores'
  return count === 1 ? '1 vendedor' : `${count} vendedores`
}

/** "15/12/2026", in the browser time zone. Copied from the inventory: a feature does not import another. */
export function formatDate(iso: string): string {
  return DATE.format(new Date(iso))
}

/** A new empty vendor line; the first one of a supplier is the primary (Purchasing 02 D3). */
export function newVendorRow(isPrimary: boolean): VendorFormRow {
  return { key: crypto.randomUUID(), id: null, name: '', phone: '', is_primary: isPrimary }
}

export function toVendorPayload(row: VendorFormRow): VendorPayload {
  return { name: row.name.trim(), phone: normalizePhone(row.phone), is_primary: row.is_primary }
}

/** description only when filled (the backend treats empty as "not informed"); phones with digits only. */
export function toCreatePayload(values: SupplierFormValues): CreateSupplierPayload {
  const description = values.description.trim()
  return {
    name: values.name.trim(),
    ...(description ? { description } : {}),
    vendors: values.vendors.map(toVendorPayload),
  }
}

/**
 * API error path → key of the form: 'name', 'description', 'vendors' or 'vendors[i].name|phone'.
 * null for a path the form does not show (Purchasing 02 §8.3; the edit form reuses it).
 */
export function toFormField(apiField: string): string | null {
  if (apiField === 'name' || apiField === 'description' || apiField === 'vendors') return apiField
  const match = /^vendors\.(\d+)\.(name|phone)$/.exec(apiField)
  return match ? `vendors[${match[1]}].${match[2]}` : null
}

/** Supplier of the API → values of the edit form (Purchasing 03 §7). */
export function toEditValues(supplier: Supplier): SupplierEditValues {
  return {
    name: supplier.name,
    description: supplier.description ?? '',
    is_active: supplier.is_active,
    vendors: supplier.vendors.map((vendor) => ({
      key: crypto.randomUUID(),
      id: vendor.id,
      name: vendor.name,
      phone: formatPhone(vendor.phone),
      is_primary: vendor.is_primary,
    })),
  }
}

interface NormalizedVendor {
  id: string | null
  name: string
  phone: string
  is_primary: boolean
}

interface NormalizedEdit {
  name: string
  description: string
  is_active: boolean
  vendors: NormalizedVendor[]
}

/** Trimmed name and description, vendors without the local key and with digit-only phones: the form to compare. */
export function normalizeEditValues(values: SupplierEditValues): NormalizedEdit {
  return {
    name: values.name.trim(),
    description: values.description.trim(),
    is_active: values.is_active,
    vendors: values.vendors.map((row) => ({
      id: row.id,
      name: row.name.trim(),
      phone: normalizePhone(row.phone),
      is_primary: row.is_primary,
    })),
  }
}

/** Added, removed or edited (name, phone or primary) vendors: one change each (Purchasing 03 §8.3). */
function vendorChanges(baseline: NormalizedVendor[], current: NormalizedVendor[]): number {
  const before = new Map(baseline.flatMap((vendor) => (vendor.id ? [[vendor.id, vendor] as const] : [])))
  const keptIds = new Set(current.flatMap((vendor) => (vendor.id ? [vendor.id] : [])))
  let changes = current.filter((vendor) => vendor.id === null).length
  changes += baseline.filter((vendor) => vendor.id && !keptIds.has(vendor.id)).length
  for (const vendor of current) {
    const old = vendor.id ? before.get(vendor.id) : undefined
    if (old && (old.name !== vendor.name || old.phone !== vendor.phone || old.is_primary !== vendor.is_primary)) changes++
  }
  return changes
}

/** Pending changes: zero means the form is clean. `itemOperations` is the count of the Purchasing 04. */
export function countChanges(baseline: SupplierEditValues, current: SupplierEditValues, itemOperations = 0): number {
  const before = normalizeEditValues(baseline)
  const now = normalizeEditValues(current)
  let count = itemOperations
  if (before.name !== now.name) count++
  if (before.description !== now.description) count++
  if (before.is_active !== now.is_active) count++
  return count + vendorChanges(before.vendors, now.vendors)
}

/** Body of the single save: only what changed, `vendors` as the whole list, the token always (D2). */
export function buildUpdatePayload(
  baseline: SupplierEditValues,
  current: SupplierEditValues,
  expectedUpdatedAt: string,
  items?: SupplierItemsBlock,
): UpdateSupplierPayload {
  const before = normalizeEditValues(baseline)
  const now = normalizeEditValues(current)
  const payload: UpdateSupplierPayload = { expected_updated_at: expectedUpdatedAt }
  if (before.name !== now.name) payload.name = now.name
  if (before.description !== now.description) payload.description = now.description === '' ? null : now.description
  if (before.is_active !== now.is_active) payload.is_active = now.is_active
  if (vendorChanges(before.vendors, now.vendors) > 0) {
    payload.vendors = now.vendors.map((vendor) => ({
      ...(vendor.id ? { id: vendor.id } : {}),
      name: vendor.name,
      phone: vendor.phone,
      is_primary: vendor.is_primary,
    }))
  }
  if (items && (items.link.length || items.set_price.length || items.unlink.length)) payload.items = items
  return payload
}

/** A copy of the form values; structuredClone cannot copy Vue's reactive proxies. */
export function cloneEditValues(values: SupplierEditValues): SupplierEditValues {
  return { ...values, vendors: values.vendors.map((row) => ({ ...row })) }
}

// --- items and prices (Purchasing 04 §8.3) ------------------------------------------------------

/** "24.5000", "l" → "R$ 24,50 / L": two places at least, up to four when the price uses them. */
export function formatUnitPrice(price: string, unit: SupplierItemRef['unit']): string {
  return `R$ ${formatDecimal(price, { minPlaces: 2, maxPlaces: 4 })} / ${UNIT_LABELS[unit]}`
}

/** "SKU LT-014 · Laticínios", or only the category without a SKU. */
export function itemMeta(item: SupplierItemRef): string {
  return item.sku ? `SKU ${item.sku} · ${item.category_name}` : item.category_name
}

/** Date and origin of the last price change; null without a price. */
export function priceUpdateText(row: SupplierItem): { date: string; source: string } | null {
  if (row.price === null || !row.price_updated_at || !row.price_source) return null
  return { date: formatDate(row.price_updated_at), source: PRICE_SOURCE_LABELS[row.price_source] }
}

export function itemsNoun(total: number): string {
  return total === 1 ? 'insumo' : 'insumos'
}

export function pendingOperations(changes: PendingItemChanges): number {
  return changes.link.length + changes.setPrice.length + changes.unlink.length
}

/** The items block of the single save, only with what exists, and the ids in the order sent. */
export function toItemsBlock(changes: PendingItemChanges): { block: SupplierItemsBlock | undefined; index: ItemsBlockIndex } {
  const index: ItemsBlockIndex = {
    link: changes.link.map((pending) => pending.item.id),
    set_price: changes.setPrice.map((pending) => pending.itemId),
    unlink: changes.unlink.map((pending) => pending.itemId),
  }
  if (pendingOperations(changes) === 0) return { block: undefined, index }
  return {
    block: {
      // A link without a price omits `price`: the backend reads None
      link: changes.link.map((pending) => ({ item_id: pending.item.id, ...(pending.price !== null ? { price: pending.price } : {}) })),
      set_price: changes.setPrice.map((pending) => ({ item_id: pending.itemId, price: pending.price })),
      unlink: index.unlink,
    },
    index,
  }
}

/** `items.{block}.{i}...` of the API → item id → message. Other paths are ignored. */
export function toItemErrors(fields: Record<string, string>, index: ItemsBlockIndex): Record<string, string> {
  const errors: Record<string, string> = {}
  for (const [path, message] of Object.entries(fields)) {
    const match = /^items\.(link|set_price|unlink)\.(\d+)/.exec(path)
    const itemId = match ? index[match[1] as keyof ItemsBlockIndex][Number(match[2])] : undefined
    if (itemId && !errors[itemId]) errors[itemId] = message
  }
  return errors
}

/** The item count the card shows: the server's plus the pending links minus the pending unlinks. */
export function effectiveItemCount(itemCount: number, changes: PendingItemChanges): number {
  return itemCount + changes.link.length - changes.unlink.length
}
