import { http } from '@/shared/api/client'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'

import { CATEGORIES_PAGE_SIZE, HISTORY_PAGE_SIZE, INVENTORY_PAGE_SIZE } from './constants'
import { categoryOptionSchema, categorySchema, suggestedCategoriesSchema } from './schemas/category.schema'
import { countOverviewSchema } from './schemas/count-overview.schema'
import {
  labelInfoSchema,
  labelLeftoverResultSchema,
  labelReturnResultSchema,
  labelUseSchema,
  lotByCodeSchema,
} from './schemas/label.schema'
import {
  historyEntrySchema,
  itemListSchema,
  itemSchema,
  itemsSummarySchema,
  recipeByItemSchema,
  similarItemSchema,
} from './schemas/item.schema'
import type {
  BaseUnitChangePayload,
  CountOverview,
  LabelInfo,
  LabelLeftoverResult,
  LabelReturnResult,
  LabelUse,
  LabelUsePayload,
  LotByCode,
  Category,
  CategoryFilters,
  CreateItemPayload,
  HistoryEntry,
  Item,
  SimilarItem,
  CategoryOption,
  InventoryFilters,
  ItemKind,
  ItemListEntry,
  ItemsSummary,
  Paginated,
  PackagePayload,
  RecipeByItem,
  SuggestedCategories,
  UpdateItemPayload,
  ItemLot,
} from './types'
import { itemLotSchema } from './schemas/lot.schema'

const listEnvelope = paginatedEnvelope(itemListSchema)
const countOverviewEnvelope = successEnvelope(countOverviewSchema)
const labelInfoEnvelope = successEnvelope(labelInfoSchema)
const labelUseEnvelope = successEnvelope(labelUseSchema)
const labelReturnEnvelope = successEnvelope(labelReturnResultSchema)
const labelLeftoverEnvelope = successEnvelope(labelLeftoverResultSchema)
const lotByCodeEnvelope = successEnvelope(lotByCodeSchema)
const labelUseUrl = (useId: string) => `/inventory/label-uses/${encodeURIComponent(useId)}`
const summaryEnvelope = successEnvelope(itemsSummarySchema)
const categoryOptionsEnvelope = successEnvelope(categoryOptionSchema.array())
const categoryEnvelope = successEnvelope(categorySchema)
const categoryListEnvelope = paginatedEnvelope(categorySchema)
const suggestedEnvelope = successEnvelope(suggestedCategoriesSchema)
const itemEnvelope = successEnvelope(itemSchema)
const similarEnvelope = successEnvelope(similarItemSchema.array())
const historyEnvelope = paginatedEnvelope(historyEntrySchema)
const recipeByItemEnvelope = successEnvelope(recipeByItemSchema)

/** Only the filled filters go to the API; with a level, the most critical comes first (D1). */
export function toListParams(filters: InventoryFilters): Record<string, string | number | boolean> {
  const params: Record<string, string | number | boolean> = { page: filters.page, page_size: INVENTORY_PAGE_SIZE }
  const search = filters.search.trim()
  if (search) params.search = search
  if (filters.categoryId) params.category_id = filters.categoryId
  if (filters.status !== 'active') params.status = filters.status
  if (filters.level) {
    params.stock_level = filters.level
    params.sort = 'stock_level'
  }
  if (filters.kind) params.kind = filters.kind
  if (filters.resale) params.is_resale = filters.resale === 'sim'
  return params
}

// The id is a validated UUID; encoded anyway, by habit
export const itemUrl = (itemId: string) => `/inventory/items/${encodeURIComponent(itemId)}`
const packageUrl = (itemId: string, packageId: string) => `${itemUrl(itemId)}/packages/${encodeURIComponent(packageId)}`
const categoryUrl = (categoryId: string) => `/inventory/categories/${encodeURIComponent(categoryId)}`

function toCategoryParams(filters: CategoryFilters): Record<string, string | number> {
  const params: Record<string, string | number> = { page: filters.page, page_size: CATEGORIES_PAGE_SIZE }
  const search = filters.search.trim()
  if (search) params.search = search
  if (filters.status) params.status = filters.status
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
    const { data } = await http.get<unknown>('/inventory/items', { params: toListParams(filters) })
    const parsed = listEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  /** The cards follow the chosen kind (decision 37); without one, the whole stock. */
  async getSummary(kind: ItemKind | null = null): Promise<ItemsSummary> {
    const { data } = await http.get<unknown>('/inventory/items/summary', kind ? { params: { kind } } : undefined)
    return summaryEnvelope.parse(data).data
  },

  async listCategoryOptions(): Promise<CategoryOption[]> {
    const { data } = await http.get<unknown>('/inventory/categories/options')
    return categoryOptionsEnvelope.parse(data).data
  },

  // --- categories (Inventory 06) ---------------------------------------------------------

  async listCategories(filters: CategoryFilters): Promise<Paginated<Category>> {
    const { data } = await http.get<unknown>('/inventory/categories', { params: toCategoryParams(filters) })
    const parsed = categoryListEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  async createCategory(name: string): Promise<Category> {
    const { data } = await http.post<unknown>('/inventory/categories', { name })
    return categoryEnvelope.parse(data).data
  },

  async createSuggestedCategories(): Promise<SuggestedCategories> {
    const { data } = await http.post<unknown>('/inventory/categories/suggested')
    return suggestedEnvelope.parse(data).data
  },

  async renameCategory(categoryId: string, name: string): Promise<Category> {
    const { data } = await http.patch<unknown>(categoryUrl(categoryId), { name })
    return categoryEnvelope.parse(data).data
  },

  async setCategoryStatus(categoryId: string, isActive: boolean): Promise<Category> {
    const { data } = await http.patch<unknown>(`${categoryUrl(categoryId)}/status`, { is_active: isActive })
    return categoryEnvelope.parse(data).data
  },

  async deleteCategory(categoryId: string): Promise<void> {
    // 204 without body: nothing to validate
    await http.delete(categoryUrl(categoryId))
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

  async updateItem(itemId: string, body: UpdateItemPayload): Promise<Item> {
    const { data } = await http.patch<unknown>(itemUrl(itemId), body)
    return itemEnvelope.parse(data).data
  },

  async changeBaseUnit(itemId: string, body: BaseUnitChangePayload): Promise<Item> {
    const { data } = await http.post<unknown>(`${itemUrl(itemId)}/base-unit-change`, body)
    return itemEnvelope.parse(data).data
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

  /** "Devolver" and "Desfazer" (count decisions 123 and 124); quantity on a whole lot only. */
  async returnLabel(useId: string, payload: { quantity?: string }): Promise<LabelReturnResult> {
    const { data } = await http.post<unknown>(`${labelUseUrl(useId)}/return`, payload)
    return labelReturnEnvelope.parse(data).data
  },

  async labelLeftover(useId: string, payload: { quantity: string }): Promise<LabelLeftoverResult> {
    const { data } = await http.post<unknown>(`${labelUseUrl(useId)}/leftover`, payload)
    return labelLeftoverEnvelope.parse(data).data
  },
}
