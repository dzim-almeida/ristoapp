import { http } from '@/shared/api/client'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'

import { ITEM_SEARCH_SIZE, MOVEMENTS_PAGE_SIZE } from './constants'
import {
  categoryOptionSchema,
  itemOptionSchema,
  movementItemSchema,
  movementLotSchema,
  movementSchema,
  movementsSummarySchema,
} from './schemas/movement.schema'
import type {
  CategoryOption,
  CreateMovementPayload,
  ItemOption,
  Movement,
  MovementItem,
  MovementLot,
  MovementsQuery,
  MovementsSummary,
  Paginated,
  Period,
} from './types'

const listEnvelope = paginatedEnvelope(movementSchema)
const summaryEnvelope = successEnvelope(movementsSummarySchema)
const categoryOptionsEnvelope = successEnvelope(categoryOptionSchema.array())
const itemOptionsEnvelope = paginatedEnvelope(itemOptionSchema)
const itemEnvelope = successEnvelope(movementItemSchema)
const movementEnvelope = successEnvelope(movementSchema)
const lotListEnvelope = paginatedEnvelope(movementLotSchema)
const lotEnvelope = successEnvelope(movementLotSchema)

const periodParams = (period: Period) => ({ created_from: period.createdFrom, created_to: period.createdTo })

/** Only the filled filters go to the API (Transactions 03 §4.1). */
export function toListParams(query: MovementsQuery): Record<string, string | number> {
  const params: Record<string, string | number> = {
    page: query.page,
    page_size: MOVEMENTS_PAGE_SIZE,
    ...periodParams(query.period),
  }
  const search = query.search.trim()
  if (search) params.search = search
  if (query.type) params.movement_type = query.type
  if (query.origin) params.origin = query.origin
  if (query.categoryId) params.category_id = query.categoryId
  return params
}

export const movementsService = {
  async listMovements(query: MovementsQuery): Promise<Paginated<Movement>> {
    const { data } = await http.get<unknown>('/inventory/movements', { params: toListParams(query) })
    const parsed = listEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  async getSummary(period: Period): Promise<MovementsSummary> {
    const { data } = await http.get<unknown>('/inventory/movements/summary', { params: periodParams(period) })
    return summaryEnvelope.parse(data).data
  },

  async listCategoryOptions(): Promise<CategoryOption[]> {
    const { data } = await http.get<unknown>('/inventory/categories/options')
    return categoryOptionsEnvelope.parse(data).data
  },

  /** Suggestions of the modal: active items only, by name or SKU (decision 34). */
  async searchItems(term: string): Promise<ItemOption[]> {
    const { data } = await http.get<unknown>('/inventory/items', {
      params: { search: term, status: 'active', page_size: ITEM_SEARCH_SIZE },
    })
    return itemOptionsEnvelope.parse(data).data
  },

  async getItem(itemId: string): Promise<MovementItem> {
    const { data } = await http.get<unknown>(`/inventory/items/${encodeURIComponent(itemId)}`)
    return itemEnvelope.parse(data).data
  },

  async createMovement(payload: CreateMovementPayload): Promise<Movement> {
    const { data } = await http.post<unknown>('/inventory/movements', payload)
    return movementEnvelope.parse(data).data
  },

  /** Admin only, with the admin's own password and a justification (Transactions 04). */
  async reverseMovement(movementId: string, payload: { password: string; reason: string }): Promise<Movement> {
    const { data } = await http.post<unknown>(`/inventory/movements/${encodeURIComponent(movementId)}/reversal`, payload)
    return movementEnvelope.parse(data).data
  },

  // --- lots (Transactions 14) -----------------------------------------------------------------

  /** The lots of a semi-prepared item, by expiry (D1). */
  async listItemLots(itemId: string): Promise<MovementLot[]> {
    const { data } = await http.get<unknown>('/inventory/lots', { params: { item_id: itemId, page: 1, page_size: 100 } })
    return lotListEnvelope.parse(data).data
  },

  async getLotByCode(code: string): Promise<MovementLot> {
    const { data } = await http.get<unknown>('/inventory/lots/by-code', { params: { code } })
    return lotEnvelope.parse(data).data
  },

  async getLot(lotId: string): Promise<MovementLot> {
    const { data } = await http.get<unknown>(`/inventory/lots/${encodeURIComponent(lotId)}`)
    return lotEnvelope.parse(data).data
  },
}
