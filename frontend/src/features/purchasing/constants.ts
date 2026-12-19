import type { BadgeTone } from '@/shared/components'

import type { PurchaseFilters, SupplierFilters } from './types'

export const SUPPLIERS_PAGE_SIZE = 20
export const PURCHASES_PAGE_SIZE = 20
export const PURCHASE_ITEM_SEARCH_MIN_LENGTH = 2
export const PURCHASE_ITEM_OPTIONS_LIMIT = 20 // mirror of the API
export const PURCHASE_FORM_FIELD_ORDER = ['name', 'description', 'lines'] as const // to focus the first error
/** Copy of movements/constants.ts (UNITS_BY_BASE): a feature does not import another (Purchasing 06 D10). */
export const UNITS_BY_BASE = {
  g: [
    { value: 'kg', label: 'Quilograma (kg)' },
    { value: 'g', label: 'Grama (g)' },
  ],
  ml: [
    { value: 'l', label: 'Litro (L)' },
    { value: 'ml', label: 'Mililitro (ml)' },
  ],
  un: [{ value: 'un', label: 'Unidade (un)' }],
} as const
export const UNIT_RATIO_TO_BASE = { kg: '1000', g: '1', l: '1000', ml: '1', un: '1' } as const
export const PURCHASE_NOT_DRAFT_NOTICE = 'Esta compra já foi feita. Os insumos não podem mais ser alterados.'
export const PURCHASE_PLACED_NOTICE = 'Compra feita. Agora é só receber as entregas de cada fornecedor.'
export const DELIVERY_MODAL_SCROLL_ROWS = 6 // frame 04: about 6 rows, header and total fixed
export const DELIVERY_SAVED_NOTICE = 'Entrega registrada. Os insumos recebidos entraram no estoque.'
export const PURCHASE_COMPLETED_NOTICE = 'Entrega registrada. Todos os insumos foram recebidos e a compra foi concluída.'
export const PURCHASE_NOT_PLACED_NOTICE = 'Esta compra não está mais aguardando recebimento.'
export const NO_SUPPLIER_ORDER_HINT = 'Insumos da compra sem fornecedor definido'
export const PURCHASE_CLOSED_NOTICE = 'Compra concluída.'
export const PURCHASE_CANCELLED_NOTICE = 'Compra cancelada.'
export const RECEIPT_CANCELLED_NOTICE = 'Recebimento cancelado. A entrada foi estornada no estoque.'
export const RECEIPT_CORRECTED_NOTICE = 'Recebimento corrigido.'
export const CANCEL_PURCHASE_BLOCKED_HINT = 'Cancele os recebimentos antes de cancelar a compra.'
export const CLOSE_REASON_PLACEHOLDER = 'Ex.: fornecedor sem estoque; compramos em outro lugar' // frame 06
export const PURCHASE_DISCARDED_NOTICE = 'Rascunho descartado.'
export const DRAFT_SAVED_NOTICE = 'Rascunho salvo.'
export const SEARCH_DEBOUNCE_MS = 300
export const RECOMMENDATIONS_COLLAPSED = 4 // rows shown before "Ver todas as N" (frame 01)
export const RECOMMENDATIONS_STALE_MS = 5 * 60_000 // the list changes only with counts and entries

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
  itemPackages: (itemId: string) => ['purchasing', 'item-packages', itemId] as const, // Purchasing 07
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
