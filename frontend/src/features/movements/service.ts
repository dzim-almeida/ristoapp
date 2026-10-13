import { http } from '@/shared/api/client'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'

import { MOVEMENTS_PAGE_SIZE } from './constants'
import { categoryOptionSchema, movementSchema, movementsSummarySchema } from './schemas/movement.schema'
import type { CategoryOption, Movement, MovementsQuery, MovementsSummary, Paginated, Period } from './types'

const listEnvelope = paginatedEnvelope(movementSchema)
const summaryEnvelope = successEnvelope(movementsSummarySchema)
const categoryOptionsEnvelope = successEnvelope(categoryOptionSchema.array())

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
}
