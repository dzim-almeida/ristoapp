import type { BadgeTone } from '@/shared/components'

import type { PurchaseFilters, SupplierFilters } from './types'

export const SUPPLIERS_PAGE_SIZE = 20
export const PURCHASES_PAGE_SIZE = 20
export const SEARCH_DEBOUNCE_MS = 300

export const PURCHASE_STATUS_BADGES = {
  draft: { label: 'Rascunho', tone: 'neutral' },
  placed: { label: 'Feita', tone: 'neutral' },
  receiving: { label: 'Recebendo', tone: 'info' }, // placed with something received (decision 12)
  completed: { label: 'Concluída', tone: 'success' },
  cancelled: { label: 'Cancelada', tone: 'danger' },
} as const satisfies Record<string, { label: string; tone: BadgeTone }>

export const PURCHASE_TAB_OPTIONS = [
  { value: 'purchases', label: 'Compras' },
  { value: 'drafts', label: 'Rascunhos' },
] as const

export const PURCHASE_STATUS_FILTER_OPTIONS = [
  { value: 'all', label: 'Todas as situações' },
  { value: 'placed', label: 'Feitas' },
  { value: 'completed', label: 'Concluídas' },
  { value: 'cancelled', label: 'Canceladas' },
] as const

/** Every write invalidates `purchasingKeys.all` (Purchasing 02 to 04 reuse these keys). */
export const purchasingKeys = {
  all: ['purchasing'] as const,
  suppliers: (filters: SupplierFilters) => ['purchasing', 'suppliers', filters] as const,
  purchases: (filters: PurchaseFilters) => ['purchasing', 'purchases', filters] as const,
  purchase: (purchaseId: string) => ['purchasing', 'purchase', purchaseId] as const,
  purchaseItemOptions: (search: string) => ['purchasing', 'purchase-item-options', search] as const, // Purchasing 06
  itemSuppliers: (itemId: string) => ['purchasing', 'item-suppliers', itemId] as const, // Purchasing 06
  recommendations: () => ['purchasing', 'recommendations'] as const, // Purchasing 07
  supplier: (supplierId: string) => ['purchasing', 'supplier', supplierId] as const,
  supplierItems: (supplierId: string, page: number) => ['purchasing', 'supplier', supplierId, 'items', page] as const,
  itemOptions: (supplierId: string, search: string) =>
    ['purchasing', 'supplier', supplierId, 'item-options', search] as const,
}

export const SUPPLIER_FORM_FIELD_ORDER = ['name', 'description', 'vendors'] as const // screen order, to focus the first error
export const SUPPLIER_CREATED_NOTICE = 'Fornecedor cadastrado. Agora vincule os insumos e informe o preço de cada um.'

export const SUPPLIER_SAVED_NOTICE = 'Alterações salvas.'
export const NOTICE_MS = 6000

export const SUPPLIER_ITEMS_PAGE_SIZE = 10
export const SUPPLIER_SAVE_ITEM_CHANGES_MAX = 100 // mirror of the API: operations per save
export const SUPPLIERS_PER_ITEM_MAX = 20 // mirror of the API
export const ITEM_SEARCH_MIN_LENGTH = 2
export const ITEM_OPTIONS_LIMIT = 20 // mirror of the API
export const PRICE_SOURCE_LABELS = {
  manual: 'Manual',
  entry: 'Entrada',
  reversal: 'Estorno',
  base_unit_change: 'Unidade alterada',
} as const
export const UNIT_LABELS = { kg: 'kg', g: 'g', l: 'L', ml: 'ml', un: 'un' } as const
