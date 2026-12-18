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
