import { http } from '@/shared/api/client'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'

import { PAGE_SIZE } from './constants'
import { executionListSchema } from './schemas/execution.schema'
import { groupOptionSchema, overviewSchema, responsibleSchema } from './schemas/overview.schema'
import { routineListSchema } from './schemas/routine.schema'
import type {
  ExecutionListEntry,
  ExecutionsQuery,
  GroupOption,
  Overview,
  Paginated,
  Responsible,
  RoutineListEntry,
  RoutinesFilters,
} from './types'

const overviewEnvelope = successEnvelope(overviewSchema)
const routinesEnvelope = paginatedEnvelope(routineListSchema)
const executionsEnvelope = paginatedEnvelope(executionListSchema)
const groupOptionsEnvelope = successEnvelope(groupOptionSchema.array())
const responsiblesEnvelope = successEnvelope(responsibleSchema.array())

type Params = Record<string, string | number>

/**
 * Parameters of GET /routines (Stock-Count 03 §5): only the filters in use. The API filters
 * active and paused; the situations of an open execution are picked from the active ones on the
 * page by the screen (D5).
 */
export function toRoutineParams(filters: RoutinesFilters, pageSize = PAGE_SIZE): Params {
  const params: Params = {}
  const search = filters.search.trim()
  if (search) params.search = search
  if (filters.groupId) params.group_id = filters.groupId
  if (filters.frequency) params.frequency = filters.frequency
  if (filters.responsibleId) params.responsible_id = filters.responsibleId
  if (filters.situation) params.status = filters.situation === 'paused' ? 'paused' : 'active'
  params.page = filters.page
  params.page_size = pageSize
  return params
}

/** Parameters of GET /executions (Stock-Count 04 §5). */
export function toExecutionParams(query: ExecutionsQuery, pageSize = PAGE_SIZE): Params {
  const params: Params = {}
  const search = query.search.trim()
  if (search) params.search = search
  if (query.origin) params.origin = query.origin
  if (query.responsibleId) params.responsible_id = query.responsibleId
  if (query.status) params.status = query.status
  if (query.dateFrom) params.date_from = query.dateFrom
  if (query.dateTo) params.date_to = query.dateTo
  params.page = query.page
  params.page_size = pageSize
  return params
}

/** One function per endpoint of /stock-count; each answer is checked against its schema. */
export const stockCountService = {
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
