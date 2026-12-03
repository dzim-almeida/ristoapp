import { http } from '@/shared/api/client'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'

import { ITEM_SEARCH_SIZE, LOSSES_PAGE_SIZE, MOVEMENTS_PAGE_SIZE } from './constants'
import {
  categoryOptionSchema,
  itemOptionSchema,
  movementItemSchema,
  movementLotSchema,
  movementSchema,
  movementsSummarySchema,
} from './schemas/movement.schema'
import { declaredLossSchema, lossesSummarySchema, lossItemOptionSchema, savedLossSchema } from './schemas/declared-loss.schema'
import type {
  CategoryOption,
  DeclaredLoss,
  DeclareLossPayload,
  LossesQuery,
  LossesSummary,
  LossItemOption,
  SavedLoss,
  UpdateLossPayload,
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

const lossesEnvelope = paginatedEnvelope(declaredLossSchema)
const lossesSummaryEnvelope = successEnvelope(lossesSummarySchema)
const savedLossEnvelope = successEnvelope(savedLossSchema)
const lossItemsEnvelope = paginatedEnvelope(lossItemOptionSchema)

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
  if (query.itemKind) params.item_kind = query.itemKind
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

  /** Suggestions of the Entrada: active raw items only, by name or SKU (decision 34, J03). */
  async searchItems(term: string): Promise<ItemOption[]> {
    const { data } = await http.get<unknown>('/inventory/items', {
      params: { search: term, status: 'active', kind: 'raw', page_size: ITEM_SEARCH_SIZE },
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

/** Only the filled filters go to the API (Stock-Count 27 §4). */
export function toLossesParams(query: LossesQuery): Record<string, string | number> {
  const params: Record<string, string | number> = { page: query.page, page_size: LOSSES_PAGE_SIZE }
  const search = query.search.trim()
  if (search) params.search = search
  if (query.actorId) params.actor_id = query.actorId
  if (query.cause) params.cause = query.cause
  if (query.occurredFrom) params.occurred_from = query.occurredFrom
  if (query.occurredTo) params.occurred_to = query.occurredTo
  return params
}

/** The losses tab (Stock-Count 27) and the writes of a declared loss (Inventory 29). */
export const declaredLossesService = {
  async listLosses(query: LossesQuery): Promise<Paginated<DeclaredLoss>> {
    const { data } = await http.get<unknown>('/stock-count/declared-losses', { params: toLossesParams(query) })
    const parsed = lossesEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  /** Raw items only: the semi-prepared one is read by its label (DECLARED_LOSS_RAW_ONLY). */
  async searchItems(term: string): Promise<LossItemOption[]> {
    const { data } = await http.get<unknown>('/inventory/items', {
      params: { search: term, status: 'active', kind: 'raw', page_size: ITEM_SEARCH_SIZE },
    })
    return lossItemsEnvelope.parse(data).data
  },

  async getSummary(): Promise<LossesSummary> {
    const { data } = await http.get<unknown>('/stock-count/declared-losses/summary')
    return lossesSummaryEnvelope.parse(data).data
  },

  async declare(payload: DeclareLossPayload): Promise<SavedLoss> {
    const { data } = await http.post<unknown>('/inventory/declared-losses', payload)
    return savedLossEnvelope.parse(data).data
  },

  async update(lossId: string, payload: UpdateLossPayload): Promise<SavedLoss> {
    const { data } = await http.patch<unknown>(`/inventory/declared-losses/${encodeURIComponent(lossId)}`, payload)
    return savedLossEnvelope.parse(data).data
  },

  /** Cancels, never deletes: the loss stays as "Cancelada" (Inventory 29 D3). */
  async cancel(lossId: string): Promise<void> {
    await http.delete(`/inventory/declared-losses/${encodeURIComponent(lossId)}`)
  },
}
