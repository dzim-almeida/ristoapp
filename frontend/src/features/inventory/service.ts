import { http } from '@/shared/api/client'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'

import { GROUPS_PAGE_SIZE, HISTORY_PAGE_SIZE, INVENTORY_PAGE_SIZE, LINKABLE_CATEGORIES_PAGE_SIZE, SUPPLIER_SEARCH_SIZE } from './constants'
import { categoryOptionSchema, categorySchema } from './schemas/category.schema'
import { countOverviewSchema } from './schemas/count-overview.schema'
import type { CostAdjustmentPayload } from './schemas/cost-adjustment.schema'
import { groupDetailSchema, groupOptionSchema, groupSchema } from './schemas/group.schema'
import {
  unitChangedSchema,
  unitChangePreviewSchema,
  type UnitChangeConversion,
  type UnitChanged,
  type UnitChangePayload,
  type UnitChangePreview,
} from './schemas/unit-change.schema'
import {
  labelInfoSchema,
  labelUseSchema,
  lotByCodeSchema,
} from './schemas/label.schema'
import {
  historyEntrySchema,
  itemCookSchema,
  itemListSchema,
  itemSchema,
  itemsSummarySchema,
  recipeByItemSchema,
  similarItemSchema,
} from './schemas/item.schema'
import type {
  CountOverview,
  LabelInfo,
  LabelUse,
  LabelUsePayload,
  LotByCode,
  Category,
  CreateItemPayload,
  HistoryEntry,
  Item,
  ItemSupplier,
  SupplierOption,
  SimilarItem,
  CategoryOption,
  InventoryFilters,
  ItemCookEntry,
  ItemListEntry,
  ItemsSummary,
  GroupDetail,
  GroupFilterOption,
  GroupFilters,
  GroupOption,
  Group,
  Paginated,
  PackagePayload,
  RecipeByItem,
  UpdateItemPayload,
  ItemLot,
} from './types'
import { itemSupplierSchema, supplierOptionSchema } from './schemas/item-supplier.schema'
import { itemLotSchema } from './schemas/lot.schema'

const listEnvelope = paginatedEnvelope(itemListSchema)
const cookListEnvelope = paginatedEnvelope(itemCookSchema)
const cookItemEnvelope = successEnvelope(itemCookSchema)
const countOverviewEnvelope = successEnvelope(countOverviewSchema)
const labelInfoEnvelope = successEnvelope(labelInfoSchema)
const labelUseEnvelope = successEnvelope(labelUseSchema)
const lotByCodeEnvelope = successEnvelope(lotByCodeSchema)
const summaryEnvelope = successEnvelope(itemsSummarySchema)
const categoryOptionsEnvelope = successEnvelope(categoryOptionSchema.array())
const categoryEnvelope = successEnvelope(categorySchema)
const categoryListEnvelope = paginatedEnvelope(categorySchema)
const groupEnvelope = successEnvelope(groupSchema)
const groupListEnvelope = paginatedEnvelope(groupSchema)
const groupOptionsEnvelope = successEnvelope(groupOptionSchema.array())
const groupDetailEnvelope = successEnvelope(groupDetailSchema)
const itemEnvelope = successEnvelope(itemSchema)
const unitChangePreviewEnvelope = successEnvelope(unitChangePreviewSchema)
const unitChangedEnvelope = successEnvelope(unitChangedSchema)
const similarEnvelope = successEnvelope(similarItemSchema.array())
const historyEnvelope = paginatedEnvelope(historyEntrySchema)
const recipeByItemEnvelope = successEnvelope(recipeByItemSchema)
const itemSuppliersEnvelope = successEnvelope(itemSupplierSchema.array())
const supplierOptionsEnvelope = paginatedEnvelope(supplierOptionSchema)

// axios writes group_id[]=a by default; the API reads the repeated form group_id=a&group_id=b (Inventory 47 §4.3)
const REPEATED_PARAMS = { indexes: null } as const

/** Only the filled filters go to the API; with a level, the most critical comes first (D1). */
export function toListParams(filters: InventoryFilters): Record<string, string | number | boolean | string[]> {
  const params: Record<string, string | number | boolean | string[]> = { page: filters.page, page_size: INVENTORY_PAGE_SIZE }
  const search = filters.search.trim()
  if (search) params.search = search
  if (filters.categoryId) params.category_id = filters.categoryId
  if (filters.groupIds.length > 0) params.group_id = filters.groupIds
  if (filters.status !== 'active') params.status = filters.status
  if (filters.level) {
    params.stock_level = filters.level
    params.sort = 'stock_level'
  }
  if (filters.resale) params.is_resale = filters.resale === 'sim'
  return params
}

// The id is a validated UUID; encoded anyway, by habit
export const itemUrl = (itemId: string) => `/inventory/items/${encodeURIComponent(itemId)}`
const packageUrl = (itemId: string, packageId: string) => `${itemUrl(itemId)}/packages/${encodeURIComponent(packageId)}`
const supplierItemUrl = (supplierId: string, itemId: string) =>
  `/inventory/suppliers/${encodeURIComponent(supplierId)}/items/${encodeURIComponent(itemId)}`
const categoryUrl = (categoryId: string) => `/inventory/categories/${encodeURIComponent(categoryId)}`

const groupUrl = (groupId: string) => `/inventory/groups/${encodeURIComponent(groupId)}`

function toGroupParams(filters: GroupFilters): Record<string, string | number | boolean> {
  const params: Record<string, string | number | boolean> = { page: filters.page, page_size: GROUPS_PAGE_SIZE }
  const search = filters.search.trim()
  if (search) params.search = search
  if (filters.cmv !== 'all') params.counts_in_cmv = filters.cmv === 'yes'
  return params
}

const itemLotsEnvelope = paginatedEnvelope(itemLotSchema)
const lotEnvelope = successEnvelope(itemLotSchema)
/** A semi-prepared item has a lot per completed order: one page holds them (Inventory 20 D2). */
export const ITEM_LOTS_PAGE_SIZE = 100

export const inventoryService = {
  // --- lots of a semi-prepared item (Inventory 20) ---------------------------------------------

  /** By expiry (PVPS), every status. */
  async listItemLots(itemId: string): Promise<ItemLot[]> {
    const { data } = await http.get<unknown>('/inventory/lots', { params: { item_id: itemId, page: 1, page_size: ITEM_LOTS_PAGE_SIZE } })
    return itemLotsEnvelope.parse(data).data
  },

  /**
   * "Descartar lote": the Perda "Validade vencida" of the whole balance (decision 69), with the
   * justification the API asks (count decision 163). Optional only while the label reading
   * (A14) has no field for it: the API then answers 422.
   */
  async discardLot(lotId: string, justification?: string): Promise<ItemLot> {
    const body = justification === undefined ? undefined : { justification }
    const { data } = await http.post<unknown>(`/inventory/lots/${encodeURIComponent(lotId)}/discard`, body)
    return lotEnvelope.parse(data).data
  },

  async listItems(filters: InventoryFilters): Promise<Paginated<ItemListEntry>> {
    const { data } = await http.get<unknown>('/inventory/items', { params: toListParams(filters), paramsSerializer: REPEATED_PARAMS })
    const parsed = listEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  /** The cook's list: the same page, validated by the cook schema (Inventory 41 §9). */
  async listCookItems(filters: InventoryFilters): Promise<Paginated<ItemCookEntry>> {
    const { data } = await http.get<unknown>('/inventory/items', { params: toListParams(filters), paramsSerializer: REPEATED_PARAMS })
    const parsed = cookListEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  /** The cards follow the groups of the filter (Inventory 47 §4.4, 49 D2). */
  async getSummary(groupIds: readonly string[] = []): Promise<ItemsSummary> {
    const params: Record<string, string[]> = {}
    if (groupIds.length > 0) params.group_id = [...groupIds]
    const { data } = await http.get<unknown>('/inventory/items/summary', { params, paramsSerializer: REPEATED_PARAMS })
    return summaryEnvelope.parse(data).data
  },

  /** The groups with their item count, for the filter of the list (Inventory 49 D3): at most 11, one page. */
  async listGroupFilterOptions(): Promise<GroupFilterOption[]> {
    const { data } = await http.get<unknown>('/inventory/groups', { params: { page: 1, page_size: 100 } })
    return groupListEnvelope
      .parse(data)
      .data.map(({ id, name, is_system, item_count }) => ({ id, name, isSystem: is_system, itemCount: item_count }))
  },

  async listCategoryOptions(): Promise<CategoryOption[]> {
    const { data } = await http.get<unknown>('/inventory/categories/options')
    return categoryOptionsEnvelope.parse(data).data
  },

  // --- groups (Inventory 48) -------------------------------------------------------------

  async listGroups(filters: GroupFilters): Promise<Paginated<Group>> {
    const { data } = await http.get<unknown>('/inventory/groups', { params: toGroupParams(filters) })
    const parsed = groupListEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  async listGroupOptions(): Promise<GroupOption[]> {
    const { data } = await http.get<unknown>('/inventory/groups/options')
    return groupOptionsEnvelope.parse(data).data
  },

  async getGroup(groupId: string): Promise<GroupDetail> {
    const { data } = await http.get<unknown>(groupUrl(groupId))
    return groupDetailEnvelope.parse(data).data
  },

  async createGroup(name: string): Promise<Group> {
    const { data } = await http.post<unknown>('/inventory/groups', { name })
    return groupEnvelope.parse(data).data
  },

  async renameGroup(groupId: string, name: string): Promise<Group> {
    const { data } = await http.patch<unknown>(groupUrl(groupId), { name })
    return groupEnvelope.parse(data).data
  },

  /** Marks or unmarks the group in the CMV (Inventory 50, admin; also the system group). */
  async setGroupCmv(groupId: string, countsInCmv: boolean): Promise<Group> {
    const { data } = await http.patch<unknown>(`${groupUrl(groupId)}/cmv`, { counts_in_cmv: countsInCmv })
    return groupEnvelope.parse(data).data
  },

  async deleteGroup(groupId: string): Promise<void> {
    // 204 without body: nothing to validate
    await http.delete(groupUrl(groupId))
  },

  async createAndLinkCategory(groupId: string, name: string): Promise<GroupDetail> {
    const { data } = await http.post<unknown>(`${groupUrl(groupId)}/categories`, { name })
    return groupDetailEnvelope.parse(data).data
  },

  async linkCategory(groupId: string, categoryId: string): Promise<GroupDetail> {
    const { data } = await http.post<unknown>(`${groupUrl(groupId)}/categories`, { category_id: categoryId })
    return groupDetailEnvelope.parse(data).data
  },

  async unlinkCategory(groupId: string, categoryId: string): Promise<void> {
    await http.delete(`${groupUrl(groupId)}/categories/${encodeURIComponent(categoryId)}`)
  },

  // --- categories (Inventory 06; the screen is the group detail since Inventory 48) --------

  /** Active and inactive categories for "Vincular existente" (up to 100: refine by typing). */
  async listLinkableCategories(search: string): Promise<Paginated<Category>> {
    const params: Record<string, string | number> = { page: 1, page_size: LINKABLE_CATEGORIES_PAGE_SIZE }
    if (search.trim()) params.search = search.trim()
    const { data } = await http.get<unknown>('/inventory/categories', { params })
    const parsed = categoryListEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  async createCategory(name: string): Promise<Category> {
    const { data } = await http.post<unknown>('/inventory/categories', { name })
    return categoryEnvelope.parse(data).data
  },

  async renameCategory(categoryId: string, name: string): Promise<Category> {
    const { data } = await http.patch<unknown>(categoryUrl(categoryId), { name })
    return categoryEnvelope.parse(data).data
  },

  async setCategoryStatus(categoryId: string, isActive: boolean): Promise<Category> {
    const { data } = await http.patch<unknown>(`${categoryUrl(categoryId)}/status`, { is_active: isActive })
    return categoryEnvelope.parse(data).data
  },

  // --- items (Inventory 07) ----------------------------------------------------------------

  async createItem(payload: CreateItemPayload): Promise<Item> {
    const { data } = await http.post<unknown>('/inventory/items', payload)
    return itemEnvelope.parse(data).data
  },

  /** The name goes in the query: it is not personal data (api-contract §1.5). */
  async findSimilarItems(
    name: string,
    options: { excludeItemId?: string | null; signal?: AbortSignal } = {},
  ): Promise<SimilarItem[]> {
    const params: Record<string, string> = { name }
    if (options.excludeItemId) params.exclude_item_id = options.excludeItemId
    const { data } = await http.get<unknown>('/inventory/items/similar', { params, signal: options.signal })
    return similarEnvelope.parse(data).data
  },

  /** The list only invalidates; the detail puts the answer in its cache (Inventory 08 §12). */
  async setItemStatus(itemId: string, isActive: boolean): Promise<Item> {
    const { data } = await http.patch<unknown>(`${itemUrl(itemId)}/status`, { is_active: isActive })
    return itemEnvelope.parse(data).data
  },

  // --- item detail (Inventory 08) ----------------------------------------------------------

  async getItem(itemId: string): Promise<Item> {
    const { data } = await http.get<unknown>(itemUrl(itemId))
    return itemEnvelope.parse(data).data
  },

  /** The cook's detail: name, unit, category and kind (Inventory 41 §10.2). */
  async getCookItem(itemId: string): Promise<ItemCookEntry> {
    const { data } = await http.get<unknown>(itemUrl(itemId))
    return cookItemEnvelope.parse(data).data
  },

  async updateItem(itemId: string, body: UpdateItemPayload): Promise<Item> {
    const { data } = await http.patch<unknown>(itemUrl(itemId), body)
    return itemEnvelope.parse(data).data
  },

  /** Inventory 61: a new average cost by hand; the answer is the item. */
  async adjustCost(itemId: string, body: CostAdjustmentPayload): Promise<Item> {
    const { data } = await http.post<unknown>(`${itemUrl(itemId)}/cost-adjustment`, body)
    return itemEnvelope.parse(data).data
  },

  async previewUnitChange(itemId: string, body: UnitChangeConversion): Promise<UnitChangePreview> {
    const { data } = await http.post<unknown>(`${itemUrl(itemId)}/unit-change/preview`, body)
    return unitChangePreviewEnvelope.parse(data).data
  },

  async changeUnit(itemId: string, body: UnitChangePayload): Promise<UnitChanged> {
    const { data } = await http.post<unknown>(`${itemUrl(itemId)}/unit-change`, body)
    return unitChangedEnvelope.parse(data).data
  },

  async deleteItem(itemId: string): Promise<void> {
    // 204 without body: nothing to validate
    await http.delete(itemUrl(itemId))
  },

  async createPackage(itemId: string, body: PackagePayload): Promise<Item> {
    const { data } = await http.post<unknown>(`${itemUrl(itemId)}/packages`, body)
    return itemEnvelope.parse(data).data
  },

  async updatePackage(itemId: string, packageId: string, body: Partial<PackagePayload>): Promise<Item> {
    const { data } = await http.patch<unknown>(packageUrl(itemId, packageId), body)
    return itemEnvelope.parse(data).data
  },

  async setPackageStatus(itemId: string, packageId: string, isActive: boolean): Promise<Item> {
    const { data } = await http.patch<unknown>(`${packageUrl(itemId, packageId)}/status`, { is_active: isActive })
    return itemEnvelope.parse(data).data
  },

  async deletePackage(itemId: string, packageId: string): Promise<void> {
    await http.delete(packageUrl(itemId, packageId))
  },

  // --- suppliers of the item (Inventory 56 §8.2) -------------------------------------------

  async listItemSuppliers(itemId: string): Promise<ItemSupplier[]> {
    const { data } = await http.get<unknown>(`${itemUrl(itemId)}/suppliers`)
    return itemSuppliersEnvelope.parse(data).data
  },

  /** Active suppliers by name or vendor, to link one to the item. */
  async searchSuppliers(term: string): Promise<SupplierOption[]> {
    const { data } = await http.get<unknown>('/inventory/suppliers', {
      params: { search: term, status: 'active', page_size: SUPPLIER_SEARCH_SIZE },
    })
    return supplierOptionsEnvelope.parse(data).data
  },

  /** The body of the answer is dropped (D5): the page reads the list again. */
  async linkSupplier(supplierId: string, itemId: string, price: string | null): Promise<void> {
    await http.post(`/inventory/suppliers/${encodeURIComponent(supplierId)}/items`, { item_id: itemId, price })
  },

  /** The `price` key always goes: null clears the price on purpose. */
  async setSupplierPrice(supplierId: string, itemId: string, price: string | null): Promise<void> {
    await http.patch(supplierItemUrl(supplierId, itemId), { price })
  },

  async unlinkSupplier(supplierId: string, itemId: string): Promise<void> {
    await http.delete(supplierItemUrl(supplierId, itemId))
  },

  async getItemHistory(itemId: string, page: number): Promise<Paginated<HistoryEntry>> {
    const { data } = await http.get<unknown>(`${itemUrl(itemId)}/history`, {
      params: { page, page_size: HISTORY_PAGE_SIZE },
    })
    const parsed = historyEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  // --- semi-prepared item (Inventory 13) ---------------------------------------------------

  /** Route of the recipes module, called here: features do not import each other (D3). */
  async getRecipeByItem(itemId: string): Promise<RecipeByItem> {
    const { data } = await http.get<unknown>(`/recipes/recipes/by-item/${encodeURIComponent(itemId)}`)
    return recipeByItemEnvelope.parse(data).data
  },

  // --- counts and label reading (Inventory 32) ------------------------------------------------

  /** Route of the stock-count module, called here: features do not import each other. */
  async getCountOverview(): Promise<CountOverview> {
    const { data } = await http.get<unknown>('/stock-count/overview')
    return countOverviewEnvelope.parse(data).data
  },

  /** What the label is now; never writes (count decision 141). */
  async getLabel(lotId: string, portionNumber: number): Promise<LabelInfo> {
    const { data } = await http.get<unknown>('/inventory/labels/by-code', {
      params: { lot_id: lotId, portion_number: portionNumber },
    })
    return labelInfoEnvelope.parse(data).data
  },

  /** The lot and its portions, for "Digitar código" (A04). */
  async getLotByCode(code: string): Promise<LotByCode> {
    const { data } = await http.get<unknown>('/inventory/lots/by-code', { params: { code } })
    return lotByCodeEnvelope.parse(data).data
  },

  /** A reading takes the label out of the stock at once (count decision 94). */
  async useLabel(payload: LabelUsePayload): Promise<LabelUse> {
    const { data } = await http.post<unknown>('/inventory/label-uses', payload)
    return labelUseEnvelope.parse(data).data
  },

  /** A reading inside an order (Production 21 D1): route of the production module, same body and answer. */
  async useLabelInOrder(orderId: string, payload: LabelUsePayload): Promise<LabelUse> {
    const { data } = await http.post<unknown>(`/production/orders/${encodeURIComponent(orderId)}/label-uses`, payload)
    return labelUseEnvelope.parse(data).data
  },

}
