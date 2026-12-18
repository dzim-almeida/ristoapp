import { formatPhone, normalizePhone } from '@/shared/utils/phone'

import type {
  CreateSupplierPayload,
  Supplier,
  SupplierEditValues,
  SupplierFormValues,
  SupplierItemsBlock,
  UpdateSupplierPayload,
  VendorFormRow,
  VendorPayload,
} from './types'

const DATE = new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: '2-digit', year: 'numeric' })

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
