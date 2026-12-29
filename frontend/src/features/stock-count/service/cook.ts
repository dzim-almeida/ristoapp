// The routes of the cook (Stock-Count 57): the same paths as the admin's; the server answers the cook with his own
// schemas (Stock-Count 50), so these functions parse with them.
import { http } from '@/shared/api/client'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'
import { cookExecutionListSchema, cookExecutionSchema } from '@/features/stock-count/schemas/cook.schema'
import type { CookExecution, CookExecutionListEntry, Paginated } from '@/features/stock-count/types'
import { COOK_LIST_PAGE_SIZE } from '@/features/stock-count/constants'

const listEnvelope = paginatedEnvelope(cookExecutionListSchema)
const executionEnvelope = successEnvelope(cookExecutionSchema)

export const cookService = {
  /** One page of the cook's counts: no filter (the server keeps only his, in progress or awaiting validation). */
  async listCookExecutions(): Promise<Paginated<CookExecutionListEntry>> {
    const { data } = await http.get<unknown>('/stock-count/executions', { params: { page: 1, page_size: COOK_LIST_PAGE_SIZE } })
    const parsed = listEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  async getCookExecution(id: string): Promise<CookExecution> {
    const { data } = await http.get<unknown>(`/stock-count/executions/${id}`)
    return executionEnvelope.parse(data).data
  },

  async submitCookCard(executionId: string, cardId: string): Promise<CookExecution> {
    const { data } = await http.post<unknown>(`/stock-count/executions/${executionId}/cards/${cardId}/submit`)
    return executionEnvelope.parse(data).data
  },
}
