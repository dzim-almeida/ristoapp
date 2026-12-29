import type { SelectOption } from '@/shared/components'

import type { BaseUnit, GroupFilters, InventoryFilters, StockLevel, SupplierPriceSource, Unit } from './types'

export const INVENTORY_PAGE_SIZE = 20

/** The API accepts searches of up to 120 characters (Inventory 03 §4.1). */
export const SEARCH_MAX = 120

/** Pause after the last key before the search reaches the URL (as Team 04 §8.3). */
export const SEARCH_DEBOUNCE_MS = 300

/** How long the success notice stays (as Team 04 §10.3). */
export const NOTICE_MS = 6000

/** Category options change little and serve the list and the registration (Inventory 07). */
export const CATEGORY_OPTIONS_STALE_MS = 60_000
/** Groups in the filter of the list: a company has at most 11 (Inventory 49 §5.2). */
export const GROUP_FILTER_MAX = 10

export const inventoryKeys = {
  all: ['inventory'] as const,
  items: (filters: InventoryFilters) => ['inventory', 'items', filters] as const,
  summary: (groupIds: readonly string[] = []) => ['inventory', 'summary', [...groupIds].sort()] as const,
  categoryOptions: ['inventory', 'category-options'] as const,
  groups: (filters: GroupFilters) => ['inventory', 'groups', filters] as const,
  groupOptions: ['inventory', 'group-options'] as const,
  groupFilterOptions: ['inventory', 'group-filter-options'] as const,
  group: (groupId: string) => ['inventory', 'group', groupId] as const,
  linkableCategories: (search: string) => ['inventory', 'linkable-categories', search] as const,
  similar: (normalizedName: string, excludeItemId: string | null) =>
    ['inventory', 'similar', normalizedName, excludeItemId] as const,
  item: (itemId: string) => ['inventory', 'item', itemId] as const,
  history: (itemId: string, page: number) => ['inventory', 'item', itemId, 'history', page] as const,
  // Starts with 'inventory': a movement also refreshes the theoretical cost (Inventory 13 §7)
  recipeByItem: (itemId: string) => ['inventory', 'item', itemId, 'recipe'] as const,
  // Inventory 20 §7
  itemLots: (itemId: string) => ['inventory', 'items', itemId, 'lots'] as const,
  // Inventory 32: the count overview is read here under 'inventory', so a write of the stock reloads it
  countOverview: () => ['inventory', 'count-overview'] as const,
  // Inventory 56: under 'inventory' (and under the item) so any write of the stock or of the item reloads them
  itemSuppliers: (itemId: string) => ['inventory', 'item', itemId, 'suppliers'] as const,
  supplierSearch: (term: string) => ['inventory', 'supplier-search', term] as const,
}

/** The lots page and the lot detail of Produções, written as text (Inventory 20 §5). */
export const LOTS_ROUTE_NAME = 'producao-lotes'
export const LOT_ROUTE_NAME = 'producao-lote'
/** The device home (production overview), written as text: features do not import each other. */
export const DEVICE_PRODUCTION_HOME_ROUTE_NAME = 'dispositivo-producao-visao-geral'

export const ITEM_GONE_NOTICE = 'Este insumo não existe mais. A lista foi atualizada.'

/** Units as shown on screen: liters with a capital L (decision 9). */
export const UNIT_LABELS: Record<Unit, string> = { kg: 'kg', g: 'g', l: 'L', ml: 'ml', un: 'un' }

export const STOCK_LEVEL_LABELS: Record<StockLevel, string> = {
  out_of_stock: 'Sem estoque',
  critical: 'Crítico',
  low: 'Baixo',
  ideal: 'Ideal',
  excess: 'Excesso',
  pending_limits: 'Limites pendentes',
}

/** The only cost of the stock (ADR-001): label of the cost line and of the detail card. */
export const AVERAGE_COST_LABEL = 'Custo médio'
/** Cost of the last purchase, shown as information only (ADR-001). */
export const LAST_PURCHASE_LABEL = 'Última compra'

export const GROUPS_PAGE_SIZE = 20
/** The "Vincular existente" list: the API caps the companies at 200 categories (Inventory 48 §9.4). */
export const LINKABLE_CATEGORIES_PAGE_SIZE = 100

export const CATEGORY_GONE_NOTICE = 'Esta categoria não existe mais. A lista foi atualizada.'
export const GROUP_GONE_NOTICE = 'Este grupo não existe mais. A lista foi atualizada.'

// Errors of the CMV option of a group (Inventory 51 §5)
export const GROUP_CMV_FORBIDDEN_NOTICE = 'Você não pode fazer esta ação.'
export const GROUP_CMV_FAILED_NOTICE = 'Não foi possível salvar. Tente novamente.'

// --- item registration (Inventory 07 §7.1) ---------------------------------------------------

export const UNIT_OPTIONS: { value: Unit; label: string }[] = [
  { value: 'kg', label: 'Quilograma (kg)' },
  { value: 'g', label: 'Grama (g)' },
  { value: 'l', label: 'Litro (L)' },
  { value: 'ml', label: 'Mililitro (ml)' },
  { value: 'un', label: 'Unidade (un)' },
]

/** Mirror of units.py (Inventory 02 §6.3): base unit and factor of each unit, as decimal text. */
export const UNIT_TO_BASE: Record<Unit, { base: BaseUnit; factor: string }> = {
  kg: { base: 'g', factor: '1000' },
  g: { base: 'g', factor: '1' },
  l: { base: 'ml', factor: '1000' },
  ml: { base: 'ml', factor: '1' },
  un: { base: 'un', factor: '1' },
}

export const BASE_UNIT_LABELS: Record<BaseUnit, string> = { g: 'Gramas (g)', ml: 'Mililitros (ml)', un: 'Unidades (un)' }

/** Mirror of the API limits (Inventory 02 §4.2): change both. */
export const ITEM_LIMITS = {
  nameMax: 120,
  skuMax: 40,
  descriptionMax: 1000,
  packageNameMax: 60,
  packagesMax: 20,
  quantityMax: '999999.999',
  factorMax: '99999.999',
  totalValueMax: '99999999.99',
  unitPriceMax: '99999.9999',
  correctionFactorMin: '1.00',
  correctionFactorMax: '99.99',
} as const

/** Help of the "Item de revenda" box (Inventory 25 §3). */
export const RESALE_HINT =
  'Vendido como vem (bebida, sobremesa pronta), sem ficha técnica. Aparece no pareamento e no registro manual de vendas.'

/** The resale filter of the overview (Inventory 25 D2): null = resale and the others. */
export const RESALE_OPTIONS: SelectOption[] = [
  { value: null, label: 'Revenda e demais' },
  { value: 'sim', label: 'Só revenda' },
  { value: 'nao', label: 'Sem revenda' },
]

/** Screen order: the first field with an error gets the focus. */
export const ITEM_FORM_FIELD_ORDER = [
  'name',
  'sku',
  'description',
  'groupId',
  'categoryId',
  'unit',
  'correctionFactor',
  'isResale',
  'initialQuantity',
  'initialUnit',
  'initialCost',
  'minStock',
  'maxStock',
  'packages',
  'suppliers',
] as const

/** Pause after the last key before the similar names are asked (Inventory 07 §8.3). */
export const SIMILAR_DEBOUNCE_MS = 300
export const SIMILAR_STALE_MS = 30_000
export const SIMILAR_MIN_LENGTH = 3

// --- item detail (Inventory 08) --------------------------------------------------------------

/** The history is a section of the page, not the whole screen (D5). */
export const HISTORY_PAGE_SIZE = 10

export const UNIT_CHANGE_HINT = 'Para mudar de grandeza (por exemplo, de kg para unidades), use Ações › Trocar unidade de medida.'
export const FACTOR_CHANGE_HINT = 'O novo fator vale para os próximos lançamentos. Os lançamentos já feitos mantêm o fator antigo.'
export const MOVEMENTS_ONLY_DEACTIVATE = 'Insumos com movimentações não podem ser excluídos.'
export const PACKAGE_GONE_NOTICE = 'Este fardo não existe mais.'

// --- "Trocar unidade de medida" (Inventory 64) ------------------------------------------------
/** Pause after the last key before the preview is asked. */
export const UNIT_CHANGE_DEBOUNCE_MS = 400
/** A recipe whose cost moved this much is marked: below it, the rounding has no practical effect (D2). */
export const UNIT_CHANGE_DEVIATION_PERCENT = '5'
/** Everything that may show the item: the change moves the live documents of every module. */
export const UNIT_CHANGE_TOUCHES = [['inventory'], ['recipes'], ['purchasing'], ['production'], ['stock-count']] as const
/** "10 kg de Queijo equivalem a quantas unidades?" */
export const HOW_MANY_UNITS: Record<Unit, string> = {
  kg: 'quantos quilos',
  g: 'quantos gramas',
  l: 'quantos litros',
  ml: 'quantos mililitros',
  un: 'quantas unidades',
}

// --- counts and label reading (Inventory 32) -------------------------------------------------------

/** The count overview of the stock-count feature, written as text (no import from another feature). */
export const COUNT_OVERVIEW_ROUTE_NAME = 'contagem-visao-geral'
export const COUNT_OVERVIEW_STALE_MS = 60_000
/** "contado há X dias": amber past 7 days and red past 14 (count decision 55, provisional, P23). */
export const COUNTED_AGO_WARNING_DAYS = 7
export const COUNTED_AGO_DANGER_DAYS = 14

// --- suppliers of the item (Inventory 56 §8.1) ----------------------------------------------------
export const SUPPLIERS_PER_ITEM_MAX = 20 // mirror of the API (Inventory 53 §6.2)
export const SUPPLIER_SEARCH_MIN_LENGTH = 2
export const SUPPLIER_SEARCH_SIZE = 20
export const SUPPLIER_SEARCH_DEBOUNCE_MS = 300

export const PRICE_SOURCE_LABELS: Record<SupplierPriceSource, string> = {
  manual: 'Manual',
  entry: 'Entrada',
  reversal: 'Estorno',
  unit_change: 'Troca de unidade',
  base_unit_change: 'Unidade alterada',
}
export const PRICE_SOURCE_FALLBACK = 'Alterado'

export const ITEM_SUPPLIER_NOTICES = {
  linked: 'Fornecedor vinculado.',
  priceSaved: 'Preço atualizado.',
  unlinked: 'Fornecedor desvinculado.',
  supplierGone: 'Este fornecedor não existe mais.',
  alreadyLinked: 'Este fornecedor já está vinculado ao insumo.',
  notLinked: 'Este fornecedor não está mais vinculado ao insumo.',
} as const
export const ITEM_SUPPLIERS_LOAD_ERROR = 'Não foi possível carregar os fornecedores.'
export const ITEM_SUPPLIER_SAVE_ERROR = 'Não foi possível salvar. Tente novamente.'

// --- suppliers on the registration (Inventory 59 §8.3) --------------------------------------------
export const NEW_ITEM_SUPPLIERS_HINT =
  'Opcional. Escolha os fornecedores deste insumo e, se quiser, o preço de cada um. Dá para fazer isso depois, no detalhe do insumo.'
export const NEW_ITEM_SUPPLIERS_EMPTY = 'Nenhum fornecedor escolhido.'
export const NEW_ITEM_PRICE_NEEDS_UNIT = 'Escolha a unidade do insumo para informar o preço.'
export const NEW_ITEM_UNIT_CHANGED = 'A unidade mudou: informe os preços de novo.'

// --- "Ajustar custo médio" (Inventory 61) ---------------------------------------------------
/** The reason of a movement typed by hand (Inventory 60 §5). */
export const COST_ADJUSTMENT_REASON_MIN = 3
export const COST_ADJUSTMENT_REASON_MAX = 200
export const COST_ADJUSTMENT_SAVE_ERROR = 'Não foi possível ajustar o custo. Tente novamente.'
export const COST_ADJUSTMENT_NOTE =
  'As saídas já lançadas não mudam. O ajuste fica no histórico de movimentações e não entra no CMV.'
export const COST_ADJUSTMENT_NO_STOCK =
  'Sem saldo: o custo novo vale para as fichas técnicas e a próxima entrada pondera a partir dele.'
