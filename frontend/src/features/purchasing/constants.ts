import type { SupplierFilters } from './types'

export const SUPPLIERS_PAGE_SIZE = 20
export const SEARCH_DEBOUNCE_MS = 300

/** Every write invalidates `purchasingKeys.all` (Purchasing 02 to 04 reuse these keys). */
export const purchasingKeys = {
  all: ['purchasing'] as const,
  suppliers: (filters: SupplierFilters) => ['purchasing', 'suppliers', filters] as const,
  supplier: (supplierId: string) => ['purchasing', 'supplier', supplierId] as const,
  supplierItems: (supplierId: string, page: number) => ['purchasing', 'supplier', supplierId, 'items', page] as const,
  itemOptions: (supplierId: string, search: string) =>
    ['purchasing', 'supplier', supplierId, 'item-options', search] as const,
}

export const SUPPLIER_FORM_FIELD_ORDER = ['name', 'description', 'vendors'] as const // screen order, to focus the first error
export const SUPPLIER_CREATED_NOTICE = 'Fornecedor cadastrado. Agora vincule os insumos e informe o preço de cada um.'

export const SUPPLIER_SAVED_NOTICE = 'Alterações salvas.'
export const NOTICE_MS = 6000
