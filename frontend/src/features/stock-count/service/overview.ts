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

  /** Admin only (Stock-Count 03 D9): the stockist would get 403. */
  async listResponsibles(): Promise<Responsible[]> {
    const { data } = await http.get<unknown>('/stock-count/responsibles')
    return responsiblesEnvelope.parse(data).data
  },
}
