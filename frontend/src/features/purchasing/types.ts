import type { z } from 'zod'

import type { supplierListEntrySchema, supplierSchema, vendorSchema } from './schemas/supplier.schema'

export type Vendor = z.infer<typeof vendorSchema>
export type SupplierListEntry = z.infer<typeof supplierListEntrySchema>
export type Supplier = z.infer<typeof supplierSchema>

/** The "situação" filter of the list: all, only active or only inactive suppliers. */
export type SupplierStatusFilter = 'all' | 'active' | 'inactive'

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
