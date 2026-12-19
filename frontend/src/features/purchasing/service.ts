import { http } from '@/shared/api/client'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'

import { SUPPLIER_ITEMS_PAGE_SIZE, SUPPLIERS_PAGE_SIZE } from './constants'
import { purchaseListEntrySchema } from './schemas/purchase.schema'
import { toPurchaseParams } from './schemas/purchase-filters.schema'
import { itemOptionSchema, supplierItemSchema } from './schemas/supplier-item.schema'
import { supplierListEntrySchema, supplierSchema } from './schemas/supplier.schema'
import type {
  CreateSupplierPayload,
  ItemOption,
  Paginated,
  PurchaseFilters,
  PurchaseListEntry,
  Supplier,
  SupplierItem,
  SupplierFilters,
  SupplierListEntry,
  UpdateSupplierPayload,
} from './types'

const purchaseListEnvelope = paginatedEnvelope(purchaseListEntrySchema)
const supplierListEnvelope = paginatedEnvelope(supplierListEntrySchema)
const supplierEnvelope = successEnvelope(supplierSchema)
const supplierItemsEnvelope = paginatedEnvelope(supplierItemSchema)
const itemOptionsEnvelope = successEnvelope(itemOptionSchema.array())

/** The phone is personal data: it never goes in the query string (api-contract §1.5). */
function toSupplierParams(filters: SupplierFilters): Record<string, string | number> {
  const params: Record<string, string | number> = { page: filters.page, page_size: SUPPLIERS_PAGE_SIZE }
  if (filters.search) params.search = filters.search
  if (filters.status !== 'all') params.status = filters.status
  return params
}

/** Calls the API; it handles no error and does not navigate (rule §2). The Purchasing 02 to 04 add to this object. */
export const supplierService = {
  async listSuppliers(filters: SupplierFilters): Promise<Paginated<SupplierListEntry>> {
    const { data } = await http.get<unknown>('/inventory/suppliers', { params: toSupplierParams(filters) })
    const parsed = supplierListEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  async getSupplier(supplierId: string): Promise<Supplier> {
    const { data } = await http.get<unknown>(`/inventory/suppliers/${encodeURIComponent(supplierId)}`)
    return supplierEnvelope.parse(data).data
  },

  async updateSupplier(supplierId: string, payload: UpdateSupplierPayload): Promise<Supplier> {
    const { data } = await http.patch<unknown>(`/inventory/suppliers/${encodeURIComponent(supplierId)}`, payload)
    return supplierEnvelope.parse(data).data
  },

  async listSupplierItems(supplierId: string, page: number): Promise<Paginated<SupplierItem>> {
    const { data } = await http.get<unknown>(`/inventory/suppliers/${encodeURIComponent(supplierId)}/items`, {
      params: { page, page_size: SUPPLIER_ITEMS_PAGE_SIZE },
    })
    const parsed = supplierItemsEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  async listItemOptions(supplierId: string, search: string): Promise<ItemOption[]> {
    const { data } = await http.get<unknown>(`/inventory/suppliers/${encodeURIComponent(supplierId)}/item-options`, {
      params: { search },
    })
    return itemOptionsEnvelope.parse(data).data
  },

  async createSupplier(payload: CreateSupplierPayload): Promise<Supplier> {
    const { data } = await http.post<unknown>('/inventory/suppliers', payload)
    return supplierEnvelope.parse(data).data
  },
}

/** The purchases (`/purchasing`, another API than the suppliers): Purchasing 06 to 09 add to this object. */
export const purchaseService = {
  async listPurchases(filters: PurchaseFilters): Promise<Paginated<PurchaseListEntry>> {
    const { data } = await http.get<unknown>('/purchasing/purchases', {
      params: toPurchaseParams(filters),
    })
    const parsed = purchaseListEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },
}
