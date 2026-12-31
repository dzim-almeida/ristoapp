// Visão Geral: indicators, the executions list and responsibles (Stock-Count 07).
import { http } from '@/shared/api/client'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'
import { PAGE_SIZE } from '@/features/stock-count/constants'
import { executionListSchema } from '@/features/stock-count/schemas/execution.schema'
import { overviewSchema, responsibleSchema } from '@/features/stock-count/schemas/overview.schema'
import type {
  ExecutionListEntry,
  ExecutionsQuery,
  Overview,
  Paginated,
  Responsible,
} from '@/features/stock-count/types'
import { PREVIOUS_COUNTS, previousCounts, type MeasuredCount } from '@/features/stock-count/utils/count-report'
import { toExecutionParams } from './requests'

const overviewEnvelope = successEnvelope(overviewSchema)
const executionsEnvelope = paginatedEnvelope(executionListSchema)
const responsiblesEnvelope = successEnvelope(responsibleSchema.array())

export const overviewService = {
  async getOverview(): Promise<Overview> {
    const { data } = await http.get<unknown>('/stock-count/overview')
    return overviewEnvelope.parse(data).data
  },

  async listExecutions(query: ExecutionsQuery, pageSize = PAGE_SIZE): Promise<Paginated<ExecutionListEntry>> {
    const { data } = await http.get<unknown>('/stock-count/executions', { params: toExecutionParams(query, pageSize) })
    const parsed = executionsEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  /**
   * The validated counts that compare with this one, for its accuracy history (Stock-Count 67 §6.5). The list
   * comes newest first in pages of 100: another page only while there are not enough.
   */
  async listPreviousCounts(current: ExecutionListEntry): Promise<MeasuredCount[]> {
    const counts: ExecutionListEntry[] = []
    for (let page = 1; ; page += 1) {
      const { data } = await http.get<unknown>('/stock-count/executions', { params: { status: 'completed', page, page_size: 100 } })
      const parsed = executionsEnvelope.parse(data)
      counts.push(...parsed.data)
      const previous = previousCounts(current, counts)
      if (previous.length === PREVIOUS_COUNTS || page >= parsed.meta.total_pages) return previous
    }
  },

  /** Admin only (Stock-Count 03 D9): the stockist would get 403. */
  async listResponsibles(): Promise<Responsible[]> {
    const { data } = await http.get<unknown>('/stock-count/responsibles')
    return responsiblesEnvelope.parse(data).data
  },
}
