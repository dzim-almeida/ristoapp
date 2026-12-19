import type { z } from 'zod'

import type { itemOptionSchema, supplierItemRefSchema, supplierItemSchema } from './schemas/supplier-item.schema'
import type { itemSupplierSchema } from './schemas/item-supplier.schema'
import type { deliveryLineSchema } from './schemas/delivery-form.schema'
import type { recommendationSchema, recommendationsSchema } from './schemas/recommendation.schema'
import type { draftLineSchema, PurchaseDraftInput } from './schemas/purchase-draft-form.schema'
import type {
  priceAnalysisLineSchema,
  priceAnalysisOrderSchema,
  priceAnalysisSchema,
  priceAnalysisTotalsSchema,
} from './schemas/price-analysis.schema'
import type {
  deliverySchema,
  lineStockSchema,
  receiptSchema,
  supplierOrderSchema,
  purchaseItemOptionSchema,
  purchaseItemSchema,
  packageRefSchema,
  purchaseListEntrySchema,
  purchaseSchema,
  purchaseStatusSchema,
  purchasesSummarySchema,
  sourceListSchema,
  supplierOptionSchema,
} from './schemas/purchase.schema'
import type {
  listLastPurchaseSchema,
  purchaseListDetailSchema,
  purchaseListFrequencySchema,
  purchaseListItemSchema,
  purchaseListProblemSchema,
  purchaseListRowSchema,
  purchaseListStatusSchema,
} from './schemas/purchase-list.schema'
import type { purchaseListFormSchema } from './schemas/purchase-list-form.schema'
import type { supplierListEntrySchema, supplierSchema, vendorSchema } from './schemas/supplier.schema'

export type Vendor = z.infer<typeof vendorSchema>
export type SupplierListEntry = z.infer<typeof supplierListEntrySchema>
/** An option of the supplier filter of the list of purchases (Purchasing 18). */
export type SupplierOption = z.infer<typeof supplierOptionSchema>
export type PurchasesSummary = z.infer<typeof purchasesSummarySchema>
/** The price analysis of a completed purchase (Purchasing 19). */
export type PriceAnalysis = z.infer<typeof priceAnalysisSchema>
export type PriceAnalysisLine = z.infer<typeof priceAnalysisLineSchema>
export type PriceAnalysisTotals = z.infer<typeof priceAnalysisTotalsSchema>
export type PriceAnalysisOrder = z.infer<typeof priceAnalysisOrderSchema>
export type PurchaseRowAction = 'open' | 'receive' | 'analysis' | 'discard' | 'cancel'
export type Supplier = z.infer<typeof supplierSchema>
export type SupplierItem = z.infer<typeof supplierItemSchema>
export type ItemOption = z.infer<typeof itemOptionSchema>
export type SupplierItemRef = z.infer<typeof supplierItemRefSchema>

/** The "situação" filter of the list: all, only active or only inactive suppliers. */
export type SupplierStatusFilter = 'all' | 'active' | 'inactive'

export type Receipt = z.infer<typeof receiptSchema>
export type Delivery = z.infer<typeof deliverySchema>
export type SupplierOrder = z.infer<typeof supplierOrderSchema>
export type Recommendation = z.infer<typeof recommendationSchema>
export type Recommendations = z.infer<typeof recommendationsSchema>
export type PackageRef = z.infer<typeof packageRefSchema>
export type Purchase = z.infer<typeof purchaseSchema>
export type PurchaseItem = z.infer<typeof purchaseItemSchema>
export type PurchaseItemOption = z.infer<typeof purchaseItemOptionSchema>
export type ItemSupplier = z.infer<typeof itemSupplierSchema>
export type LineStock = z.infer<typeof lineStockSchema>
export type DraftLine = z.infer<typeof draftLineSchema>
export type PurchaseDraftValues = PurchaseDraftInput

/** What the draft screen shows after a refused save (Purchasing 06 §7.4): a banner, a stale snapshot or errors by field. */
export interface PurchaseFeedback {
  alert: string | null
  stale: boolean
  notFound: boolean
  /** `name`, `description`, `lines.{i}.quantity|measure|supplierId|item`. */
  fields: Record<string, string>
}

export interface PurchaseItemRequest {
  item_id: string
  quantity: string
  unit?: string
  package_id?: string
  supplier_id: string | null
}
export interface CreatePurchaseBody {
  name: string
  description?: string
  items: PurchaseItemRequest[]
  /** The list "Fazer compra" came from (Purchasing 11, used by Purchasing 17); sent only when there is one. */
  source_list_id?: string
}
export interface UpdatePurchaseBody {
  expected_updated_at: string
  name?: string
  description?: string | null
  items?: PurchaseItemRequest[]
}

export type SourceList = z.infer<typeof sourceListSchema>

// Purchase lists (Purchasing 14 §7.3)
export type PurchaseListRow = z.infer<typeof purchaseListRowSchema>
export type PurchaseListDetail = z.infer<typeof purchaseListDetailSchema>
export type PurchaseListItem = z.infer<typeof purchaseListItemSchema> & {
  /** Only on an item picked in the form and not saved yet: the price of its last purchase, as the search knows it (quantity and date come with the save). */
  pending_last_price?: string | null
}
export type PurchaseListLastPurchase = z.infer<typeof listLastPurchaseSchema>
export type PurchaseListFrequency = z.infer<typeof purchaseListFrequencySchema>
export type PurchaseListStatus = z.infer<typeof purchaseListStatusSchema>
export type PurchaseListProblem = z.infer<typeof purchaseListProblemSchema>

/** The "situação" filter of the list of purchase lists. */
export type PurchaseListStatusFilter = 'all' | 'active' | 'inactive'

/** The filters of the list of lists (Purchasing 15): the "situação" and the search. */
export interface PurchaseListFilters {
  status: PurchaseListStatusFilter
  search: string
  page: number
}

/** `POST /purchase-lists` (Purchasing 10 §5). `starts_on` defaults to today in the list's time zone. */
export interface CreatePurchaseListBody {
  name: string
  description?: string
  frequency: PurchaseListFrequency
  weekdays?: number[]
  month_day?: number
  starts_on?: string
  item_ids: string[]
}

/** `PATCH /purchase-lists/{id}`: `description`, `weekdays` and `month_day` accept `null` to clear; `item_ids` is the full list. */
export interface UpdatePurchaseListBody {
  expected_updated_at: string
  name?: string
  description?: string | null
  frequency?: PurchaseListFrequency
  weekdays?: number[] | null
  month_day?: number | null
  starts_on?: string
  status?: PurchaseListStatus
  item_ids?: string[]
}

export type PurchaseListFormValues = z.input<typeof purchaseListFormSchema>

/** What the list form shows after a refused save (Purchasing 16 §7.2). `fields`: `name`, `description`, `weekdays`, `monthDay`, `startsOn`, `items`, `items.{itemId}`. */
export interface PurchaseListFeedback {
  alert: string | null
  stale: boolean
  notFound: boolean
  limit: boolean
  fields: Record<string, string>
}

export type PurchaseStatus = z.infer<typeof purchaseStatusSchema>
export type PurchaseListEntry = z.infer<typeof purchaseListEntrySchema>

/** The two lists of the Compras screen (Purchasing 05 D3). */
export type PurchaseTab = 'purchases' | 'drafts'
/** The "situação" filter of the Compras tab: Feitas, Concluídas, Canceladas, or all of them. */
export type PurchaseStatusFilter = 'all' | 'placed' | 'completed' | 'cancelled'
/** The period of the Compras tab, as in Movimentações; "todo" is no period at all (the default). */
export type PurchasePeriodPreset = 'todo' | 'hoje' | '7-dias' | 'mes' | 'personalizado'

export interface PurchaseFilters {
  tab: PurchaseTab
  status: PurchaseStatusFilter
  search: string
  page: number
  /**
   * The date of the purchase, only in the Compras tab (Purchasing 18). `start` and `end` (`YYYY-MM-DD`) are set only when the
   * preset is "personalizado"; the other presets become days when the list is asked (`toPurchaseParams`).
   */
  period: { preset: PurchasePeriodPreset; start: string | null; end: string | null }
  /** Only in the Compras tab (Purchasing 18). */
  supplierId: string | null
}

export interface SupplierFilters {
  search: string
  status: SupplierStatusFilter
  page: number
}

// Same shape as the other lists: features do not import each other (frontend rule §3)
export interface PaginationMeta {
  page: number
  page_size: number
  total_items: number
  total_pages: number
}

export interface Paginated<T> {
  data: T[]
  meta: PaginationMeta
}

/** A vendor line of the form; `key` is a local id for v-for only, `id` the server id (null when new). */
export interface VendorFormRow {
  key: string
  id: string | null
  name: string
  /** The masked text typed; the payload uses only the digits. */
  phone: string
  is_primary: boolean
}

export interface SupplierFormValues {
  name: string
  description: string
  vendors: VendorFormRow[]
}

export interface VendorPayload {
  name: string
  phone: string
  is_primary: boolean
}

export interface CreateSupplierPayload {
  name: string
  description?: string
  vendors: VendorPayload[]
}

/** Errors per vendor line, by field name. */
export type VendorRowErrors = Array<{ name?: string; phone?: string }>

/** What the form shows after a failed submit; the form only displays it (as AddMemberFeedback does). */
export interface SupplierFeedback {
  /** General message above the form (network, 5xx...); null when it is about fields. */
  alert: string | null
  /** Keys: 'name', 'description', 'vendors' and 'vendors[i].name|phone'. */
  fields: Record<string, string>
  /** First field with an error, in screen order. */
  focus: string | null
}

/** The items block of the single save (Inventory 53 §4.1); the Purchasing 04 fills it. */
export interface SupplierItemsBlock {
  link: Array<{ item_id: string; price?: string | null }>
  set_price: Array<{ item_id: string; price: string | null }> // the key is required: null clears
  unlink: string[]
}

export interface UpdateSupplierPayload {
  expected_updated_at: string // the updated_at the form loaded (Q1)
  name?: string
  description?: string | null // null clears it
  is_active?: boolean
  vendors?: Array<{ id?: string; name: string; phone: string; is_primary: boolean }> // the whole list
  items?: SupplierItemsBlock
}

export interface SupplierEditValues {
  name: string
  description: string
  is_active: boolean
  vendors: VendorFormRow[]
}

/** What the edit form shows after a failed save (Purchasing 03 §8.6). */
export interface SaveFeedback {
  alert: string | null
  /** Keys: 'name', 'description', 'is_active', 'vendors' and 'vendors[i].name|phone'. */
  fields: Record<string, string>
  /** The snapshot is old (SUPPLIER_CHANGED, VENDOR_NOT_FOUND): only reloading is safe. */
  stale: boolean
  notFound: boolean
  focus: string | null
  /** Errors of the items block by item id (Purchasing 04 §8.7); nothing was saved, the pending changes stay. */
  itemErrors: Record<string, string>
}

// --- items and prices (Purchasing 04 §7.3) ----------------------------------------------------

export interface PendingLink {
  item: SupplierItemRef
  price: string | null
}

/** An item already linked whose price changed; `page` is where its row is. */
export interface PendingPrice {
  itemId: string
  price: string | null
  page: number
}

export interface PendingUnlink {
  itemId: string
  page: number
}

export interface PendingItemChanges {
  link: PendingLink[]
  setPrice: PendingPrice[]
  unlink: PendingUnlink[]
}

/** Item ids of the items block, in the order sent: the `{i}` of an `items.{block}.{i}` error maps back to them. */
export interface ItemsBlockIndex {
  link: string[]
  set_price: string[]
  unlink: string[]
}

// --- Receiving (Purchasing 08) -----------------------------------------------------------------
export type DeliveryLineValues = z.infer<typeof deliveryLineSchema>

export interface ReceivedLineBody {
  purchase_item_id: string
  quantity: string
  unit?: string
  package_id?: string
  total_value: string
}
export interface ReceiveDeliveryBody {
  supplier_id: string | null
  received: ReceivedLineBody[]
  missed: string[]
  received_at: string
  without_supplier: boolean
}

/** What the receiving screen shows after a refused delivery (Purchasing 08 §6.3, §8.5). */
export interface DeliveryFeedback {
  /** Alert inside the confirm modal. */
  modal: string | null
  /** Alert on the Pedido card (the modal is closed). */
  card: string | null
  /** `{purchaseItemId: {quantity|totalValue|item: message}}` */
  lines: Record<string, Record<string, string>>
  /** The error of the date field of the modal. */
  when: string | null
  supplierProblem: 'inactive' | 'not_linked' | null
  /** The lines of the Pedido changed under the screen: "Recarregar compra". */
  mismatch: boolean
  notPlaced: boolean
  notFound: boolean
  /** The line that named the unlinked supplier, for the text of the alert. */
  problemItemId: string | null
}

// --- Closing and adjusting (Purchasing 09) --------------------------------------------------------
export interface CorrectReceiptBody {
  quantity: string
  unit?: string
  package_id?: string
  total_value: string
  without_supplier: boolean
  reason: string
  password: string
}

/** What a dialog of Purchasing 09 shows after a refusal (§6.2). */
export interface ActionFeedback {
  alert: string | null
  /** `reason`, `password`, `quantity`, `totalValue`. */
  fields: Record<string, string>
  /** Somebody changed the purchase: the dialog closes, the purchase is read again and this message is the notice. */
  gone: string | null
  /** The supplier of the receipt is not linked or inactive any more (the correction offers "Corrigir sem fornecedor"). */
  supplierProblem: boolean
  notFound: boolean
}
