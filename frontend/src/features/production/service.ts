import type { AxiosInstance } from 'axios'

import { http } from '@/shared/api/client'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'

import { LOT_LABEL_USES_PAGE_SIZE, LOT_MOVEMENTS_PAGE_SIZE, LOTS_PAGE_SIZE, ORDERS_PAGE_SIZE, RECIPE_SEARCH_SIZE } from './constants'
import {
  chosenRecipeSchema,
  createdOrderSchema,
  orderPreviewSchema,
  subRecipeOptionSchema,
} from './schemas/new-order.schema'
import {
  anyLotListItemSchema,
  anyLotSchema,
  itemCategoryOptionSchema,
  lotLabelsSchema,
  lotMovementSchema,
  lotsSummarySchema,
} from './schemas/lot.schema'
import {
  categoryOptionSchema,
  closedOrderSchema,
  labelUseSchema,
  orderListItemSchema,
  orderSchema,
  ordersSummarySchema,
} from './schemas/order.schema'
import type {
  AnyLot,
  AnyLotListItem,
  CancellationPayload,
  CategoryOption,
  ChosenRecipe,
  ClosedOrder,
  CompletionPayload,
  CreatedOrder,
  DayPeriod,
  ItemCategoryOption,
  DiscardPayload,
  LotLossPayload,
  ReverseReadingPayload,
  LabelUse,
  LotLabels,
  LotMovement,
  LotsFilters,
  LotsSummary,
  Order,
  OperatorIdentity,
  OrderLinePayload,
  OrderListItem,
  OrderPreview,
  OrdersQuery,
  OrdersSummary,
  Paginated,
  SubRecipeOption,
} from './types'

const listEnvelope = paginatedEnvelope(orderListItemSchema)
const summaryEnvelope = successEnvelope(ordersSummarySchema)
const subRecipesEnvelope = paginatedEnvelope(subRecipeOptionSchema)
const recipeEnvelope = successEnvelope(chosenRecipeSchema)
const previewEnvelope = successEnvelope(orderPreviewSchema)
const createdEnvelope = successEnvelope(createdOrderSchema.array())
const orderEnvelope = successEnvelope(orderSchema)
const closedEnvelope = successEnvelope(closedOrderSchema)
const categoryOptionsEnvelope = successEnvelope(categoryOptionSchema.array())
const lotListEnvelope = paginatedEnvelope(anyLotListItemSchema)
const lotEnvelope = successEnvelope(anyLotSchema)
const lotsSummaryEnvelope = successEnvelope(lotsSummarySchema)
const lotLabelsEnvelope = successEnvelope(lotLabelsSchema)
const lotMovementsEnvelope = paginatedEnvelope(lotMovementSchema)
const itemCategoryOptionsEnvelope = successEnvelope(itemCategoryOptionSchema.array())
const labelReverseEnvelope = successEnvelope(labelUseSchema)
const labelUsesEnvelope = paginatedEnvelope(labelUseSchema)

// Routes of the inventory, called here: features do not import each other (Production 08 §6)
const lotUrl = (lotId: string) => `/inventory/lots/${encodeURIComponent(lotId)}`

/** Only the filled filters of the lots go to the API; the order is by expiry (PVPS). Without any filter, depleted lots stay out. */
export function toLotsParams(filters: LotsFilters): Record<string, string | number> {
  const params: Record<string, string | number> = { page: filters.page, page_size: LOTS_PAGE_SIZE }
  const search = filters.search.trim()
  if (search) params.search = search
  if (filters.status) params.status = filters.status
  if (filters.categoryId) params.category_id = filters.categoryId
  // Depleted lots show only on request: with a search, a status or a category (Production 24)
  if (!search && !filters.status && !filters.categoryId) params.exclude_depleted = 'true'
  return params
}

// The id is a validated UUID; encoded anyway, by habit
const orderUrl = (orderId: string) => `/production/orders/${encodeURIComponent(orderId)}`

/** Only the filled filters go to the API; without them it lists every order. */
export function toListParams(query: OrdersQuery): Record<string, string | number> {
  const params: Record<string, string | number> = { page: query.page, page_size: ORDERS_PAGE_SIZE }
  const search = query.search.trim()
  if (search) params.search = search
  if (query.status) params.status = query.status
  if (query.categoryId) params.category_id = query.categoryId
  if (query.period) {
    params.created_from = query.period.createdFrom
    params.created_to = query.period.createdTo
  }
  return params
}

/**
 * The calls of the production. The app and the shared device (Production 19) share the paths: the
 * device client points to /api/v1/operational, and its writes carry who did them (`operator`:
 * the declared cook, or the cook and the PIN). The app never passes an operator.
 */
export function createProductionService(client: AxiosInstance) {
  return {
    async listOrders(query: OrdersQuery): Promise<Paginated<OrderListItem>> {
      const { data } = await client.get<unknown>('/production/orders', { params: toListParams(query) })
      const parsed = listEnvelope.parse(data)
      return { data: parsed.data, meta: parsed.meta }
    },

    async getSummary(day: DayPeriod): Promise<OrdersSummary> {
      const { data } = await client.get<unknown>('/production/orders/summary', {
        params: { day_from: day.dayFrom, day_to: day.dayTo },
      })
      return summaryEnvelope.parse(data).data
    },

    /** Active recipe categories for the filter (no import from features/recipes). */
    async listCategoryOptions(): Promise<CategoryOption[]> {
      const { data } = await client.get<unknown>('/recipes/categories/options')
      return categoryOptionsEnvelope.parse(data).data
    },

    // --- Nova Produção (Production 05) ---------------------------------------------------------

    /** Active sub-recipes by name, category or ingredient (the recipes list, Tech-spec 04). */
    async searchSubRecipes(search: string): Promise<SubRecipeOption[]> {
      const { data } = await client.get<unknown>('/recipes/recipes', {
        params: { search, recipe_type: 'sub_recipe', status: 'active', page_size: RECIPE_SEARCH_SIZE },
      })
      return subRecipesEnvelope.parse(data).data
    },

    async getRecipe(recipeId: string): Promise<ChosenRecipe> {
      const { data } = await client.get<unknown>(`/recipes/recipes/${encodeURIComponent(recipeId)}`)
      return recipeEnvelope.parse(data).data
    },

    async previewOrders(lines: OrderLinePayload[]): Promise<OrderPreview> {
      const { data } = await client.post<unknown>('/production/orders/preview', { lines })
      return previewEnvelope.parse(data).data
    },

    async openOrders(lines: OrderLinePayload[], operator?: OperatorIdentity): Promise<CreatedOrder[]> {
      const { data } = await client.post<unknown>('/production/orders', { lines, ...operator })
      return createdEnvelope.parse(data).data
    },

    // --- detail and closing (Production 06) ----------------------------------------------------

    async getOrder(orderId: string): Promise<Order> {
      const { data } = await client.get<unknown>(orderUrl(orderId))
      return orderEnvelope.parse(data).data
    },

    async completeOrder(orderId: string, payload: CompletionPayload, operator?: OperatorIdentity): Promise<ClosedOrder> {
      const { data } = await client.post<unknown>(`${orderUrl(orderId)}/completion`, { ...payload, ...operator })
      return closedEnvelope.parse(data).data
    },

    async cancelOrder(orderId: string, payload: CancellationPayload, operator?: OperatorIdentity): Promise<ClosedOrder> {
      const { data } = await client.post<unknown>(`${orderUrl(orderId)}/cancellation`, { ...payload, ...operator })
      return closedEnvelope.parse(data).data
    },

    // --- lots (Production 08) ------------------------------------------------------------------

    async listLots(filters: LotsFilters): Promise<Paginated<AnyLotListItem>> {
      const { data } = await client.get<unknown>('/inventory/lots', { params: toLotsParams(filters) })
      const parsed = lotListEnvelope.parse(data)
      return { data: parsed.data, meta: parsed.meta }
    },

    async getLotsSummary(): Promise<LotsSummary> {
      const { data } = await client.get<unknown>('/inventory/lots/summary')
      return lotsSummaryEnvelope.parse(data).data
    },

    async getLot(lotId: string): Promise<AnyLot> {
      const { data } = await client.get<unknown>(lotUrl(lotId))
      return lotEnvelope.parse(data).data
    },

    async getLotLabels(lotId: string): Promise<LotLabels> {
      const { data } = await client.get<unknown>(`${lotUrl(lotId)}/labels`)
      return lotLabelsEnvelope.parse(data).data
    },

    /** Records the print before window.print() (decision 77, D2); answers the labels again. */
    async registerLabelPrints(lotId: string, portionIds: string[], operator?: OperatorIdentity): Promise<LotLabels> {
      const { data } = await client.post<unknown>(`${lotUrl(lotId)}/label-prints`, { portion_ids: portionIds, ...operator })
      return lotLabelsEnvelope.parse(data).data
    },

    async listLotMovements(lotId: string, page: number): Promise<Paginated<LotMovement>> {
      const { data } = await client.get<unknown>(`${lotUrl(lotId)}/movements`, {
        params: { page, page_size: LOT_MOVEMENTS_PAGE_SIZE },
      })
      const parsed = lotMovementsEnvelope.parse(data)
      return { data: parsed.data, meta: parsed.meta }
    },

    /** "Descartar vencido": the whole balance of an expired lot, with the justification (decisions 69 and 163). */
    /** "Descartar vencido": the whole balance of an expired lot, with the justification (decision 163). */
    async discardLot(lotId: string, payload: DiscardPayload, operator?: OperatorIdentity): Promise<AnyLot> {
      const { data } = await client.post<unknown>(`${lotUrl(lotId)}/discard`, { ...payload, ...operator })
      return lotEnvelope.parse(data).data
    },

    /** "Registrar perda" of a lot: the portions chosen, or the whole pot (decision 162). */
    async registerLotLoss(lotId: string, payload: LotLossPayload, operator?: OperatorIdentity): Promise<AnyLot> {
      const { data } = await client.post<unknown>(`${lotUrl(lotId)}/losses`, { ...payload, ...operator })
      return lotEnvelope.parse(data).data
    },

    async getLotByCode(code: string): Promise<AnyLot> {
      const { data } = await client.get<unknown>('/inventory/lots/by-code', { params: { code } })
      return lotEnvelope.parse(data).data
    },

    // --- readings and the reversal of a reading (Production 23, decision 152) ----------------

    /** Reverses a reading (admin, with the password and the reason). The label goes back to stock. */
    async reverseReading(useId: string, payload: ReverseReadingPayload): Promise<LabelUse> {
      const { data } = await client.post<unknown>(`/inventory/label-uses/${encodeURIComponent(useId)}/reversal`, payload)
      return labelReverseEnvelope.parse(data).data
    },

    /** The readings of a lot: the newest of each label is its "Última leitura" (D6). */
    async listLotLabelUses(lotId: string): Promise<LabelUse[]> {
      const { data } = await client.get<unknown>(`${lotUrl(lotId)}/label-uses`, {
        params: { page: 1, page_size: LOT_LABEL_USES_PAGE_SIZE },
      })
      return labelUsesEnvelope.parse(data).data
    },

    /** Inventory categories of the lots filter. */
    async listItemCategoryOptions(): Promise<ItemCategoryOption[]> {
      const { data } = await client.get<unknown>('/inventory/categories/options')
      return itemCategoryOptionsEnvelope.parse(data).data
    },
  }
}

export type ProductionService = ReturnType<typeof createProductionService>

export const productionService = createProductionService(http)
