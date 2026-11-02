import { http } from '@/shared/api/client'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'

import { ORDERS_PAGE_SIZE, RECIPE_SEARCH_SIZE } from './constants'
import {
  chosenRecipeSchema,
  createdOrderSchema,
  orderPreviewSchema,
  subRecipeOptionSchema,
} from './schemas/new-order.schema'
import {
  categoryOptionSchema,
  closedOrderSchema,
  orderListItemSchema,
  orderSchema,
  ordersSummarySchema,
} from './schemas/order.schema'
import type {
  CancellationPayload,
  CategoryOption,
  ChosenRecipe,
  ClosedOrder,
  CreatedOrder,
  DayPeriod,
  Order,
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

export const productionService = {
  async listOrders(query: OrdersQuery): Promise<Paginated<OrderListItem>> {
    const { data } = await http.get<unknown>('/production/orders', { params: toListParams(query) })
    const parsed = listEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  async getSummary(day: DayPeriod): Promise<OrdersSummary> {
    const { data } = await http.get<unknown>('/production/orders/summary', {
      params: { day_from: day.dayFrom, day_to: day.dayTo },
    })
    return summaryEnvelope.parse(data).data
  },

  /** Active recipe categories for the filter (no import from features/recipes). */
  async listCategoryOptions(): Promise<CategoryOption[]> {
    const { data } = await http.get<unknown>('/recipes/categories/options')
    return categoryOptionsEnvelope.parse(data).data
  },

  // --- Nova Produção (Production 05) ---------------------------------------------------------

  /** Active sub-recipes by name, category or ingredient (the recipes list, Tech-spec 04). */
  async searchSubRecipes(search: string): Promise<SubRecipeOption[]> {
    const { data } = await http.get<unknown>('/recipes/recipes', {
      params: { search, recipe_type: 'sub_recipe', status: 'active', page_size: RECIPE_SEARCH_SIZE },
    })
    return subRecipesEnvelope.parse(data).data
  },

  async getRecipe(recipeId: string): Promise<ChosenRecipe> {
    const { data } = await http.get<unknown>(`/recipes/recipes/${encodeURIComponent(recipeId)}`)
    return recipeEnvelope.parse(data).data
  },

  async previewOrders(lines: OrderLinePayload[]): Promise<OrderPreview> {
    const { data } = await http.post<unknown>('/production/orders/preview', { lines })
    return previewEnvelope.parse(data).data
  },

  async openOrders(lines: OrderLinePayload[]): Promise<CreatedOrder[]> {
    const { data } = await http.post<unknown>('/production/orders', { lines })
    return createdEnvelope.parse(data).data
  },

  // --- detail and closing (Production 06) ----------------------------------------------------

  async getOrder(orderId: string): Promise<Order> {
    const { data } = await http.get<unknown>(orderUrl(orderId))
    return orderEnvelope.parse(data).data
  },

  async completeOrder(orderId: string, actualQuantity: string): Promise<ClosedOrder> {
    const { data } = await http.post<unknown>(`${orderUrl(orderId)}/completion`, { actual_quantity: actualQuantity })
    return closedEnvelope.parse(data).data
  },

  async cancelOrder(orderId: string, payload: CancellationPayload): Promise<ClosedOrder> {
    const { data } = await http.post<unknown>(`${orderUrl(orderId)}/cancellation`, payload)
    return closedEnvelope.parse(data).data
  },
}
