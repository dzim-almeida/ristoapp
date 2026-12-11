// Visão Geral: indicators, the lists of its tabs, group options and responsibles (Stock-Count 07).
import { http } from '@/shared/api/client'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'
import { PAGE_SIZE } from '@/features/stock-count/constants'
import { executionListSchema } from '@/features/stock-count/schemas/execution.schema'
import { groupOptionSchema, overviewSchema, responsibleSchema } from '@/features/stock-count/schemas/overview.schema'
import { routineListSchema } from '@/features/stock-count/schemas/routine.schema'
import type {
  ExecutionListEntry,
  ExecutionsQuery,
  GroupOption,
  Overview,
  Paginated,
  Responsible,
  RoutineListEntry,
  RoutinesFilters,
} from '@/features/stock-count/types'
import { toExecutionParams, toRoutineParams } from './requests'

const overviewEnvelope = successEnvelope(overviewSchema)
const routinesEnvelope = paginatedEnvelope(routineListSchema)
const executionsEnvelope = paginatedEnvelope(executionListSchema)
const groupOptionsEnvelope = successEnvelope(groupOptionSchema.array())
const responsiblesEnvelope = successEnvelope(responsibleSchema.array())

export const overviewService = {
  async getOverview(): Promise<Overview> {
    const { data } = await http.get<unknown>('/stock-count/overview')
    return overviewEnvelope.parse(data).data
  },

  /** pageSize 1: only the total, for the count beside the tab (D7). */
  async listRoutines(filters: RoutinesFilters, pageSize = PAGE_SIZE): Promise<Paginated<RoutineListEntry>> {
    const { data } = await http.get<unknown>('/stock-count/routines', { params: toRoutineParams(filters, pageSize) })
    const parsed = routinesEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  async listExecutions(query: ExecutionsQuery, pageSize = PAGE_SIZE): Promise<Paginated<ExecutionListEntry>> {
    const { data } = await http.get<unknown>('/stock-count/executions', { params: toExecutionParams(query, pageSize) })
    const parsed = executionsEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  async listGroupOptions(): Promise<GroupOption[]> {
    const { data } = await http.get<unknown>('/stock-count/groups/options')
    return groupOptionsEnvelope.parse(data).data
  },

  /** Admin only (Stock-Count 03 D9): the stockist would get 403. */
  async listResponsibles(): Promise<Responsible[]> {
    const { data } = await http.get<unknown>('/stock-count/responsibles')
    return responsiblesEnvelope.parse(data).data
  },
}
