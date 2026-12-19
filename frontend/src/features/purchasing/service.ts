import { http } from '@/shared/api/client'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'

import { PURCHASE_LISTS_PAGE_SIZE, SUPPLIER_ITEMS_PAGE_SIZE, SUPPLIER_OPTIONS_PAGE_SIZE, SUPPLIERS_PAGE_SIZE } from './constants'
import { itemSupplierSchema } from './schemas/item-supplier.schema'
import { itemPackagesSchema, recommendationsSchema } from './schemas/recommendation.schema'
import { purchaseItemOptionSchema, purchaseListEntrySchema, purchaseSchema, purchasesSummarySchema, supplierOptionSchema } from './schemas/purchase.schema'
import { toPurchaseParams } from './schemas/purchase-filters.schema'
import { toPurchaseListParams } from './schemas/purchase-list-filters.schema'
import { priceAnalysisSchema } from './schemas/price-analysis.schema'
import { purchaseListDetailSchema, purchaseListRowSchema } from './schemas/purchase-list.schema'
import { itemOptionSchema, supplierItemSchema } from './schemas/supplier-item.schema'
import { supplierListEntrySchema, supplierSchema } from './schemas/supplier.schema'
import type {
  CreateSupplierPayload,
  ItemOption,
  CorrectReceiptBody,
  CreatePurchaseBody,
  CreatePurchaseListBody,
  ItemSupplier,
  PackageRef,
  Paginated,
  PriceAnalysis,
  Purchase,
  PurchaseFilters,
  PurchaseItemOption,
  PurchaseListDetail,
  PurchaseListEntry,
  PurchaseListFilters,
  PurchaseListRow,
  PurchasesSummary,
  ReceiveDeliveryBody,
  Recommendations,
  UpdatePurchaseBody,
  UpdatePurchaseListBody,
  Supplier,
  SupplierItem,
  SupplierFilters,
  SupplierListEntry,
  SupplierOption,
  UpdateSupplierPayload,
} from './types'

const purchaseListEnvelope = paginatedEnvelope(purchaseListEntrySchema)
const purchasesSummaryEnvelope = successEnvelope(purchasesSummarySchema)
const supplierOptionsEnvelope = paginatedEnvelope(supplierOptionSchema)
const purchaseEnvelope = successEnvelope(purchaseSchema)
const priceAnalysisEnvelope = successEnvelope(priceAnalysisSchema)
const purchaseListsEnvelope = paginatedEnvelope(purchaseListRowSchema)
const purchaseListDetailEnvelope = successEnvelope(purchaseListDetailSchema)
const recommendationsEnvelope = successEnvelope(recommendationsSchema)
const itemPackagesEnvelope = successEnvelope(itemPackagesSchema)
const purchaseItemOptionsEnvelope = successEnvelope(purchaseItemOptionSchema.array())
const itemSuppliersEnvelope = successEnvelope(itemSupplierSchema.array())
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

  /** Every supplier (up to the API page maximum) for the filter of the list of purchases, with the inactive ones (D5). */
  async listSupplierOptions(): Promise<{ options: SupplierOption[]; total: number }> {
    const { data } = await http.get<unknown>('/inventory/suppliers', { params: { page: 1, page_size: SUPPLIER_OPTIONS_PAGE_SIZE } })
    const parsed = supplierOptionsEnvelope.parse(data)
    return { options: parsed.data, total: parsed.meta.total_items }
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

  /** The numbers of the month for the cards (Purchasing 12). */
  async getPurchasesSummary(): Promise<PurchasesSummary> {
    const { data } = await http.get<unknown>('/purchasing/purchases/summary')
    return purchasesSummaryEnvelope.parse(data).data
  },

  async getPurchase(purchaseId: string): Promise<Purchase> {
    const { data } = await http.get<unknown>(`/purchasing/purchases/${encodeURIComponent(purchaseId)}`)
    return purchaseEnvelope.parse(data).data
  },

  /** Estimated x paid of a completed purchase (Purchasing 13 revision 1); 409 `PURCHASE_NOT_COMPLETED` otherwise. */
  async getPriceAnalysis(purchaseId: string): Promise<PriceAnalysis> {
    const { data } = await http.get<unknown>(`/purchasing/purchases/${encodeURIComponent(purchaseId)}/price-analysis`)
    return priceAnalysisEnvelope.parse(data).data
  },

  async createPurchase(body: CreatePurchaseBody): Promise<Purchase> {
    const { data } = await http.post<unknown>('/purchasing/purchases', body)
    return purchaseEnvelope.parse(data).data
  },

  async updatePurchase(purchaseId: string, body: UpdatePurchaseBody): Promise<Purchase> {
    const { data } = await http.patch<unknown>(`/purchasing/purchases/${encodeURIComponent(purchaseId)}`, body)
    return purchaseEnvelope.parse(data).data
  },

  async confirmPurchase(purchaseId: string, expectedUpdatedAt: string): Promise<Purchase> {
    const { data } = await http.post<unknown>(`/purchasing/purchases/${encodeURIComponent(purchaseId)}/confirm`, {
      expected_updated_at: expectedUpdatedAt,
    })
    return purchaseEnvelope.parse(data).data
  },

  async discardPurchase(purchaseId: string): Promise<void> {
    await http.delete(`/purchasing/purchases/${encodeURIComponent(purchaseId)}`)
  },

  async listPurchaseItemOptions(search: string): Promise<PurchaseItemOption[]> {
    const { data } = await http.get<unknown>('/purchasing/purchases/item-options', { params: { search } })
    return purchaseItemOptionsEnvelope.parse(data).data
  },

  /** "Concluir compra": the pending lines are cancelled with the reason (Purchasing 04 §4.4). */
  async closePurchase(purchaseId: string, reason: string): Promise<Purchase> {
    const { data } = await http.post<unknown>(`/purchasing/purchases/${encodeURIComponent(purchaseId)}/close`, { reason })
    return purchaseEnvelope.parse(data).data
  },

  /** "Cancelar compra": only without an active receipt (Purchasing 02 §4.6). */
  async cancelPurchase(purchaseId: string, reason: string): Promise<Purchase> {
    const { data } = await http.post<unknown>(`/purchasing/purchases/${encodeURIComponent(purchaseId)}/cancel`, { reason })
    return purchaseEnvelope.parse(data).data
  },

  /** Reverses the Entrada of a received line; the password is sent as typed (Purchasing 04 §4.2). */
  async cancelReceipt(purchaseId: string, purchaseItemId: string, body: { reason: string; password: string }): Promise<Purchase> {
    const path = `/purchasing/purchases/${encodeURIComponent(purchaseId)}/items/${encodeURIComponent(purchaseItemId)}/cancel-receipt`
    const { data } = await http.post<unknown>(path, body)
    return purchaseEnvelope.parse(data).data
  },

  /** Reverses the receipt and enters the corrected one (Purchasing 04 §4.3), `201`. */
  async correctReceipt(purchaseId: string, purchaseItemId: string, body: CorrectReceiptBody): Promise<Purchase> {
    const path = `/purchasing/purchases/${encodeURIComponent(purchaseId)}/items/${encodeURIComponent(purchaseItemId)}/correct`
    const { data } = await http.post<unknown>(path, body)
    return purchaseEnvelope.parse(data).data
  },

  /** One delivery of a Pedido: every pending line of it comes in `received` or `missed` (Purchasing 08 §6.2). */
  async receiveDelivery(purchaseId: string, body: ReceiveDeliveryBody): Promise<Purchase> {
    const { data } = await http.post<unknown>(`/purchasing/purchases/${encodeURIComponent(purchaseId)}/deliveries`, body)
    return purchaseEnvelope.parse(data).data
  },

  /** The items to buy (Purchasing 03 Revision 1): no quantity, price or package. */
  async getRecommendations(): Promise<Recommendations> {
    const { data } = await http.get<unknown>('/purchasing/purchases/recommendations')
    return recommendationsEnvelope.parse(data).data
  },

  /** The active packages of an item, by name: lines that came from a suggestion do not know them (Purchasing 07 §8.4). */
  async getItemPackages(itemId: string): Promise<PackageRef[]> {
    const { data } = await http.get<unknown>(`/inventory/items/${encodeURIComponent(itemId)}`)
    const { packages } = itemPackagesEnvelope.parse(data).data
    return packages
      .filter((each) => each.is_active)
      .map(({ id, name, factor }) => ({ id, name, factor }))
      .sort((a, b) => a.name.localeCompare(b.name, 'pt-BR'))
  },

  /** The suppliers of an item: the route of the inventory (Purchasing 06 D6), read with a schema of this feature. */
  async listItemSuppliers(itemId: string): Promise<ItemSupplier[]> {
    const { data } = await http.get<unknown>(`/inventory/items/${encodeURIComponent(itemId)}/suppliers`)
    return itemSuppliersEnvelope.parse(data).data
  },

  /** The lists of purchase (Purchasing 10 §4.1): `status` only when not "all", `search` only when filled. */
  async listPurchaseLists(filters: PurchaseListFilters, pageSize = PURCHASE_LISTS_PAGE_SIZE): Promise<Paginated<PurchaseListRow>> {
    const { data } = await http.get<unknown>('/purchasing/purchase-lists', { params: toPurchaseListParams(filters, pageSize) })
    const parsed = purchaseListsEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  async getPurchaseList(listId: string): Promise<PurchaseListDetail> {
    const { data } = await http.get<unknown>(`/purchasing/purchase-lists/${encodeURIComponent(listId)}`)
    return purchaseListDetailEnvelope.parse(data).data
  },

  async createPurchaseList(body: CreatePurchaseListBody): Promise<PurchaseListDetail> {
    const { data } = await http.post<unknown>('/purchasing/purchase-lists', body)
    return purchaseListDetailEnvelope.parse(data).data
  },

  async updatePurchaseList(listId: string, body: UpdatePurchaseListBody): Promise<PurchaseListDetail> {
    const { data } = await http.patch<unknown>(`/purchasing/purchase-lists/${encodeURIComponent(listId)}`, body)
    return purchaseListDetailEnvelope.parse(data).data
  },

  async deletePurchaseList(listId: string): Promise<void> {
    await http.delete(`/purchasing/purchase-lists/${encodeURIComponent(listId)}`)
  },
}
