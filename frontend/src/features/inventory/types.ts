import type { z } from 'zod'

import type { itemSupplierSchema, supplierOptionSchema } from './schemas/item-supplier.schema'

import type {
  categoryFormSchema,
  categoryOptionSchema,
  categoryRefSchema,
  categorySchema,
} from './schemas/category.schema'
import type {
  groupCategorySchema,
  itemGroupRefSchema,
  groupDetailSchema,
  groupFormSchema,
  groupOptionSchema,
  groupSchema,
} from './schemas/group.schema'
import type {
  baseUnitSchema,
  itemKindSchema,
  stockLevelFilterSchema,
  stockLevelSchema,
  unitSchema,
} from './schemas/common.schema'
import type {
  historyEntrySchema,
  itemCookSchema,
  itemListSchema,
  itemSchema,
  itemsSummarySchema,
  packageSchema,
  recipeByItemSchema,
  similarItemSchema,
} from './schemas/item.schema'
import type { itemLotSchema, lotSituationSchema } from './schemas/lot.schema'
import type { countOverviewSchema } from './schemas/count-overview.schema'
import type {
  labelInfoSchema,
  labelUseSchema,
  lotByCodeSchema,
  lotRefSchema,
  portionStatusSchema,
} from './schemas/label.schema'
import type { labelBatchResultSchema, labelBatchSchema, lotPortionSchema, printLabelsSchema } from './schemas/label-batch.schema'

export type Unit = z.infer<typeof unitSchema>
export type BaseUnit = z.infer<typeof baseUnitSchema>
export type StockLevel = z.infer<typeof stockLevelSchema>
export type StockLevelFilter = z.infer<typeof stockLevelFilterSchema>
export type ItemKind = z.infer<typeof itemKindSchema>
export type CategoryRef = z.infer<typeof categoryRefSchema>
export type CategoryOption = z.infer<typeof categoryOptionSchema>
/** The group an item belongs to, as the item reads carry it (Inventory 47 §4.4). */
export type ItemGroupRef = z.infer<typeof itemGroupRefSchema>
export type ItemListEntry = z.infer<typeof itemListSchema>
/** A row of the list for the cook: name, unit, category and kind only (Inventory 41). */
export type ItemCookEntry = z.infer<typeof itemCookSchema>
export type ItemsSummary = z.infer<typeof itemsSummarySchema>

export type ItemStatusFilter = 'active' | 'inactive' | 'all'

export interface InventoryFilters {
  /** '' = no search */
  search: string
  categoryId: string | null
  /** [] = every group (Inventory 49 §5.2) */
  groupIds: string[]
  status: ItemStatusFilter
  level: StockLevelFilter | null
  /** null = resale and the others (Inventory 25 D2) */
  resale: ResaleFilter | null
  page: number
}

/** "revenda" of the URL: only resale items or only the others (Inventory 25). */
export type ResaleFilter = 'sim' | 'nao'

// Same shape as the team list: features do not import each other (frontend rule §3)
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

/** Actions of a row of the item table (Inventory 05 §10). */
/** Actions of the item menus. "Declarar perda" left Estoque (Inventory 41, decision 159). */
export type ItemAction = { kind: 'deactivate' } | { kind: 'reactivate' }

// --- categories (Inventory 06) -------------------------------------------------------------

export type Category = z.infer<typeof categorySchema>
export type CategoryFormValues = z.input<typeof categoryFormSchema>

/** Status filter of the categories of a group, kept on screen only (Inventory 48 D8). */
export type CategoryStatusFilter = 'active' | 'inactive' | null // null = every category

// --- groups (Inventory 48) -------------------------------------------------------------------

export type Group = z.infer<typeof groupSchema>
export type GroupOption = z.infer<typeof groupOptionSchema>
export type GroupCategory = z.infer<typeof groupCategorySchema>
export type GroupDetail = z.infer<typeof groupDetailSchema>

/** A group of the filter of the item list, with the items it holds (Inventory 49 D3). */
export interface GroupFilterOption {
  id: string
  name: string
  isSystem: boolean
  itemCount: number
}
export type GroupFormValues = z.input<typeof groupFormSchema>

/** The "CMV" filter of the group list (Inventory 51 §6): every group, only the ones that count, only the others. */
export type GroupCmvFilter = 'all' | 'yes' | 'no'

export interface GroupFilters {
  /** '' = no search */
  search: string
  page: number
  cmv: GroupCmvFilter
}

/** Actions of a row of the group table (Inventory 48 §8.3). */
export type GroupAction = { kind: 'view' } | { kind: 'rename' } | { kind: 'delete' }
/** Actions of a row of the category table of a group (Inventory 48 §9.3). */
export type GroupCategoryAction =
  | { kind: 'rename' }
  | { kind: 'deactivate' }
  | { kind: 'reactivate' }
  | { kind: 'unlink' }

// --- item registration (Inventory 07) ------------------------------------------------------

export type Item = z.infer<typeof itemSchema>
export type ItemPackage = z.infer<typeof packageSchema>
export type SimilarItem = z.infer<typeof similarItemSchema>

/** Unit of the initial stock: a unit of the same quantity or a package of the form list. */
export type InitialUnitChoice = { kind: 'unit'; unit: Unit } | { kind: 'package'; index: number }

export interface PackageFormRow {
  name: string
  /** BaseDecimalInput text, 3 places. */
  factorQuantity: string | null
  factorUnit: Unit | null
}

/** Values of the item form; the same shape serves the registration, the edition and the
 * base unit change (Inventory 07 §7.3, Inventory 08 §7). Decimals as fixed-point text. */
export interface ItemFormValues {
  name: string
  sku: string
  description: string
  /** Required (Inventory 47: the group is the classification of an item). */
  groupId: string | null
  /** Optional, and only one linked to the group. */
  categoryId: string | null
  unit: Unit | null
  initialQuantity: string | null
  initialUnit: InitialUnitChoice | null
  costMode: 'total' | 'unit_price'
  initialCost: string | null
  minStock: string | null
  maxStock: string | null
  /** Default correction factor, 2 places (Inventory 13 §6.2). */
  correctionFactor: string | null
  /** Sold as it comes; raw items only (Inventory 25). */
  isResale: boolean
  packages: PackageFormRow[]
}

/** Body of POST /inventory/items (Inventory 02 §4.2). */
export interface CreateItemPayload {
  name: string
  sku: string | null
  group_id: string
  category_id: string | null
  description: string | null
  unit: Unit
  min_stock: string
  max_stock: string
  packages: { name: string; factor: { quantity: string; unit: Unit } }[]
  initial_stock: { quantity: string; unit?: Unit; package_index?: number }
  initial_cost?: { total_value: string } | { unit_price: string }
  correction_factor: string
  is_resale: boolean
  /** Linked in the same transaction as the item (Inventory 57); the key is left out without suppliers. */
  suppliers?: { supplier_id: string; price: string | null }[]
}

/** A supplier chosen on the registration form; the price is per display unit of the item (Inventory 58). */
export interface NewItemSupplier {
  supplierId: string
  name: string
  vendorName: string | null
  price: string | null
}

// --- item detail (Inventory 08) --------------------------------------------------------------

export type HistoryEntry = z.infer<typeof historyEntrySchema>
export type RecipeByItem = z.infer<typeof recipeByItemSchema>

/** Body of PATCH /inventory/items/{id}: only what changed (Inventory 04 §4.2). */
export interface UpdateItemPayload {
  name?: string
  sku?: string | null
  group_id?: string
  category_id?: string | null
  description?: string | null
  unit?: Unit
  min_stock?: string
  max_stock?: string
  correction_factor?: string
  is_resale?: boolean
}

/** Body of POST /inventory/items/{id}/base-unit-change (Inventory 04 §4.5). */
export type BaseUnitChangePayload = Pick<
  CreateItemPayload,
  'unit' | 'min_stock' | 'max_stock' | 'packages' | 'initial_stock' | 'initial_cost'
>

/** Body of the package routes (Inventory 04 §4.7). */
export interface PackagePayload {
  name: string
  factor: { quantity: string; unit: Unit }
}

/** What a history entry needs besides itself to be read (Inventory 08 §9.6). */
export interface HistoryContext {
  /** Current base unit of the item: quantities of entries that did not change it. */
  baseUnit: BaseUnit
  /** Name of a category id, or null when it is not among the options (inactive, deleted). */
  categoryName: (categoryId: string) => string | null
  /** Name of a group id, or null when it is not known (Inventory 49 §8.4). */
  groupName: (groupId: string) => string | null
}

// --- lots of a semi-prepared item (Inventory 20) -------------------------------------------------

export type ItemLot = z.infer<typeof itemLotSchema>
export type LotSituation = z.infer<typeof lotSituationSchema>

// --- label reading (Inventory 32) ------------------------------------------------------------

export type CountOverview = z.infer<typeof countOverviewSchema>
export type PortionStatus = z.infer<typeof portionStatusSchema>
export type LotRef = z.infer<typeof lotRefSchema>
export type LabelUse = z.infer<typeof labelUseSchema>
export type LabelInfo = z.infer<typeof labelInfoSchema>
export type LotByCode = z.infer<typeof lotByCodeSchema>

export interface LabelUsePayload {
  lot_id: string
  portion_number: number
  /** Whole lot only, fixed point. */
  quantity?: string
  corrects_use_id?: string
}

// --- the device label reading (Operational 10) ---------------------------------------------------

export type LotPortion = z.infer<typeof lotPortionSchema>
export type LabelBatchResult = z.infer<typeof labelBatchResultSchema>
export type LabelBatch = z.infer<typeof labelBatchSchema>
export type PrintLabels = z.infer<typeof printLabelsSchema>

/** One operation of POST /operational/labels/batch (Operational 09 §4, Operational 11). */
export type LabelOperation =
  | { kind: 'use'; lot_id: string; portion_number: number; quantity?: string; corrects_use_id?: string }
  | { kind: 'return'; use_id: string; quantity?: string }
  | { kind: 'leftover'; use_id?: string; use_index?: number; quantity: string }

export interface LabelBatchPayload {
  operator_id: string
  pin: string
  order_id?: string
  operations: LabelOperation[]
}

// --- suppliers of the item (Inventory 56) -------------------------------------------------------

export type SupplierPriceSource = 'manual' | 'entry' | 'reversal' | 'base_unit_change'
export type ItemSupplier = z.infer<typeof itemSupplierSchema>
export type SupplierOption = z.infer<typeof supplierOptionSchema>
