import { http } from '@/shared/api/client'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'

import { EVENTS_PAGE_SIZE, ITEM_SEARCH_SIZE, PAGE_SIZE } from './constants'
import { executionListSchema } from './schemas/execution.schema'
import type { SelectionBody } from './schemas/ad-hoc-form.schema'
import type { GroupBody } from './schemas/group-form.schema'
import { executionSchema } from './schemas/execution-detail.schema'
import { countLabelReadSchema, countLabelSchema, executionItemSchema } from './schemas/item.schema'
import { pendingsPreviewSchema, pendingsSchema } from './schemas/pendings.schema'
import { countReportSchema, type CountReport } from './schemas/report.schema'
import { cmvCyclesSchema, cycleDetailSchema, type CmvCycles, type CycleDetail } from './schemas/cmv.schema'
import { itemLotSchema, resultItemSchema, resultSummarySchema } from './schemas/result.schema'
import type { ExcludeItemBody, RecountBatchBody, RecountBody, ReverseCountBody, ValidateBody } from './schemas/review-actions.schema'
import { roundSchema } from './schemas/round.schema'
import { eventSchema } from './schemas/event.schema'
import type { CorrectionBody } from './schemas/correction-form.schema'
import type { LateCountBody } from './schemas/late-count-form.schema'
import type { MeasurementsBody } from './schemas/measurement-form.schema'
import { selectionPreviewSchema } from './schemas/preview.schema'
import { routinePreviewSchema, routineSchema } from './schemas/routine-detail.schema'
import type { RoutineBody } from './schemas/routine-form.schema'
import { groupListSchema, groupSchema } from './schemas/group.schema'
import { categoryOptionSchema, itemOptionSchema } from './schemas/item-option.schema'
import { groupOptionSchema, overviewSchema, responsibleSchema } from './schemas/overview.schema'
import { routineListSchema } from './schemas/routine.schema'
import type {
  CategoryOption,
  CountLabel,
  CountLabelRead,
  Pendings,
  PendingsPreview,
  Execution,
  ExecutionEvent,
  ExecutionItem,
  ExecutionListEntry,
  ExecutionsQuery,
  Group,
  GroupListEntry,
  GroupOption,
  GroupsFilters,
  ItemOption,
  ItemSearch,
  ItemLot,
  ItemsQuery,
  Overview,
  Paginated,
  Responsible,
  Divergence,
  ResultFilters,
  ResultItem,
  ResultSummary,
  Round,
  Routine,
  RoutineListEntry,
  RoutinePreview,
  RoutinesFilters,
  SelectionPreview,
} from './types'

const overviewEnvelope = successEnvelope(overviewSchema)
const reportEnvelope = successEnvelope(countReportSchema)
const cmvCyclesEnvelope = successEnvelope(cmvCyclesSchema)
const cycleDetailEnvelope = successEnvelope(cycleDetailSchema)
const routinesEnvelope = paginatedEnvelope(routineListSchema)
const executionsEnvelope = paginatedEnvelope(executionListSchema)
const groupOptionsEnvelope = successEnvelope(groupOptionSchema.array())
const responsiblesEnvelope = successEnvelope(responsibleSchema.array())
const groupsEnvelope = paginatedEnvelope(groupListSchema)
const groupEnvelope = successEnvelope(groupSchema)
const itemOptionsEnvelope = paginatedEnvelope(itemOptionSchema)
const categoryOptionsEnvelope = successEnvelope(categoryOptionSchema.array())
const routineEnvelope = successEnvelope(routineSchema)
const routinePreviewEnvelope = successEnvelope(routinePreviewSchema)
const executionEnvelope = successEnvelope(executionSchema)
const selectionPreviewEnvelope = successEnvelope(selectionPreviewSchema)
const itemsEnvelope = paginatedEnvelope(executionItemSchema)
const itemEnvelope = successEnvelope(executionItemSchema)
const itemListEnvelope = successEnvelope(executionItemSchema.array())
const resultEnvelope = paginatedEnvelope(resultItemSchema)
const resultSummaryEnvelope = successEnvelope(resultSummarySchema)
const lotsEnvelope = successEnvelope(itemLotSchema.array())
const roundsEnvelope = successEnvelope(roundSchema.array())
const eventsEnvelope = paginatedEnvelope(eventSchema)
const countLabelReadEnvelope = successEnvelope(countLabelReadSchema)
const countLabelsEnvelope = successEnvelope(countLabelSchema.array())
const pendingsEnvelope = successEnvelope(pendingsSchema)
const pendingsPreviewEnvelope = successEnvelope(pendingsPreviewSchema)

/** POST /executions/{id}/labels: by the typed code or by the QR; the weight only for a whole-lot pot. */
export type CountLabelBody = ({ code: string } | { lot_id: string; portion_number: number }) & {
  weight?: string
  weight_unit?: string
}

/** POST /routines/preview: nothing is saved; the groups may be missing while the form is half filled. */
export interface RoutinePreviewBody {
  frequency: RoutineBody['frequency']
  weekdays?: number[] | null
  month_day?: number | null
  starts_on?: string | null
  all_items?: boolean
  group_ids?: string[]
}

/** POST /executions: the selection and who counts; null fields are the caller's defaults. */
export interface CreateExecutionBody extends SelectionBody {
  responsible_id: string | null
  modality: 'blind' | 'open' | null
  instructions: string | null
  start: boolean
}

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
  if (query.routineId) params.routine_id = query.routineId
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

/** Parameters of GET /executions/{id}/items (Stock-Count 05 §5): the frozen group, the status, the search. */
export function toItemsParams(query: ItemsQuery): Params {
  const params: Params = {}
  if (query.groupId) params.group_id = query.groupId
  if (query.status) params.status = query.status
  const search = query.search.trim()
  if (search) params.search = search
  params.page = query.page
  params.page_size = query.pageSize
  return params
}

/** Parameters of GET /executions/{id}/result (Stock-Count 06 §5): 20 per page. */
export function toResultParams(filters: ResultFilters): Params {
  const params: Params = {}
  const search = filters.search.trim()
  if (search) params.search = search
  if (filters.groupId) params.group_id = filters.groupId
  if (filters.divergence !== 'all') params.divergence = filters.divergence
  params.page = filters.page
  params.page_size = PAGE_SIZE
  return params
}

/** Parameters of GET /groups (Stock-Count 02 §5): all situations when the filter is off. */
export function toGroupParams(filters: GroupsFilters): Params {
  const params: Params = {}
  const search = filters.search.trim()
  if (search) params.search = search
  if (filters.categoryId) params.category_id = filters.categoryId
  if (filters.status) params.status = filters.status
  params.page = filters.page
  params.page_size = PAGE_SIZE
  return params
}

/** Parameters of GET /inventory/items for the add items dialog (Stock-Count 08 §8 and §9.4). */
export function toItemSearchParams(query: ItemSearch): Record<string, string | number | boolean> {
  const params: Record<string, string | number | boolean> = { status: 'active', page_size: ITEM_SEARCH_SIZE }
  const search = query.search.trim()
  if (search) params.search = search
  if (query.categoryId) params.category_id = query.categoryId
  // "Bruto" is a raw item not sold as it comes; "Revenda" is sold as it comes (sales decision 28)
  if (query.type === 'raw') Object.assign(params, { kind: 'raw', is_resale: false })
  if (query.type === 'resale') params.is_resale = true
  if (query.type === 'semi_prepared') params.kind = 'semi_prepared'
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

  // --- groups (Stock-Count 08) -------------------------------------------------------------------

  async listGroups(filters: GroupsFilters): Promise<Paginated<GroupListEntry>> {
    const { data } = await http.get<unknown>('/stock-count/groups', { params: toGroupParams(filters) })
    const parsed = groupsEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  async getGroup(id: string): Promise<Group> {
    const { data } = await http.get<unknown>(`/stock-count/groups/${id}`)
    return groupEnvelope.parse(data).data
  },

  async createGroup(body: GroupBody): Promise<Group> {
    const { data } = await http.post<unknown>('/stock-count/groups', body)
    return groupEnvelope.parse(data).data
  },

  /** PATCH: only the fields that changed. */
  async updateGroup(id: string, body: Partial<GroupBody>): Promise<Group> {
    const { data } = await http.patch<unknown>(`/stock-count/groups/${id}`, body)
    return groupEnvelope.parse(data).data
  },

  async setGroupStatus(id: string, isActive: boolean): Promise<Group> {
    const { data } = await http.patch<unknown>(`/stock-count/groups/${id}/status`, { is_active: isActive })
    return groupEnvelope.parse(data).data
  },

  /** Active items for the add items dialog: one page of up to 100 (§9.4). */
  async searchItems(query: ItemSearch): Promise<Paginated<ItemOption>> {
    const { data } = await http.get<unknown>('/inventory/items', { params: toItemSearchParams(query) })
    const parsed = itemOptionsEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  async listCategoryOptions(): Promise<CategoryOption[]> {
    const { data } = await http.get<unknown>('/inventory/categories/options')
    return categoryOptionsEnvelope.parse(data).data
  },

  // --- routines and ad hoc counts (Stock-Count 09) ---------------------------------------------

  async getRoutine(id: string): Promise<Routine> {
    const { data } = await http.get<unknown>(`/stock-count/routines/${id}`)
    return routineEnvelope.parse(data).data
  },

  async createRoutine(body: RoutineBody): Promise<Routine> {
    const { data } = await http.post<unknown>('/stock-count/routines', body)
    return routineEnvelope.parse(data).data
  },

  /** PATCH: only the fields that changed. */
  async updateRoutine(id: string, body: Partial<RoutineBody>): Promise<Routine> {
    const { data } = await http.patch<unknown>(`/stock-count/routines/${id}`, body)
    return routineEnvelope.parse(data).data
  },

  async setRoutineStatus(id: string, status: 'active' | 'paused'): Promise<Routine> {
    const { data } = await http.patch<unknown>(`/stock-count/routines/${id}/status`, { status })
    return routineEnvelope.parse(data).data
  },

  async previewRoutine(body: RoutinePreviewBody): Promise<RoutinePreview> {
    const { data } = await http.post<unknown>('/stock-count/routines/preview', body)
    return routinePreviewEnvelope.parse(data).data
  },

  /** "Iniciar": idempotent on the server; the responsible only when the default one was disabled. */
  async startOccurrence(routineId: string, scheduledFor: string, responsibleId?: string): Promise<Execution> {
    const body = responsibleId ? { scheduled_for: scheduledFor, responsible_id: responsibleId } : { scheduled_for: scheduledFor }
    const { data } = await http.post<unknown>(`/stock-count/routines/${routineId}/occurrences`, body)
    return executionEnvelope.parse(data).data
  },

  async cancelDay(routineId: string, scheduledFor: string, reason: string): Promise<Execution> {
    const { data } = await http.post<unknown>(`/stock-count/routines/${routineId}/occurrences/cancel`, { scheduled_for: scheduledFor, reason })
    return executionEnvelope.parse(data).data
  },

  async getExecution(id: string): Promise<Execution> {
    const { data } = await http.get<unknown>(`/stock-count/executions/${id}`)
    return executionEnvelope.parse(data).data
  },

  async previewSelection(body: SelectionBody): Promise<SelectionPreview> {
    const { data } = await http.post<unknown>('/stock-count/executions/preview', body)
    return selectionPreviewEnvelope.parse(data).data
  },

  async createExecution(body: CreateExecutionBody): Promise<Execution> {
    // null is the server's default (the caller, blind): it is not sent
    const payload = Object.fromEntries(Object.entries(body).filter(([key, value]) => value !== null || key === 'instructions'))
    const { data } = await http.post<unknown>('/stock-count/executions', payload)
    return executionEnvelope.parse(data).data
  },

  // --- progress and measurement (Stock-Count 10) ---------------------------------------------

  async listExecutionItems(id: string, query: ItemsQuery): Promise<Paginated<ExecutionItem>> {
    const { data } = await http.get<unknown>(`/stock-count/executions/${id}/items`, { params: toItemsParams(query) })
    const parsed = itemsEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  /** Every item of the count, in pages of 100 (up to 1000): the labels per group (Stock-Count 19). */
  async listAllExecutionItems(id: string): Promise<ExecutionItem[]> {
    const items: ExecutionItem[] = []
    for (let page = 1; ; page += 1) {
      const { data } = await http.get<unknown>(`/stock-count/executions/${id}/items`, { params: { page, page_size: 100 } })
      const parsed = itemsEnvelope.parse(data)
      items.push(...parsed.data)
      if (page >= parsed.meta.total_pages) return items
    }
  },

  /** One item read again (a version conflict, an item that left the count). */
  async getExecutionItem(id: string, itemId: string): Promise<ExecutionItem> {
    const { data } = await http.get<unknown>(`/stock-count/executions/${id}/items/${itemId}`)
    return itemEnvelope.parse(data).data
  },

  /** PATCH with the version read: the server refuses an old one (ITEM_VERSION_CONFLICT). */
  async saveMeasurements(id: string, itemId: string, body: MeasurementsBody): Promise<ExecutionItem> {
    const { data } = await http.patch<unknown>(`/stock-count/executions/${id}/items/${itemId}`, body)
    return itemEnvelope.parse(data).data
  },

  // --- labels in the count (Stock-Count 19) -------------------------------------------------------

  /** One reading for the whole count: the label goes to its own item, which becomes counted. */
  async readCountLabel(id: string, body: CountLabelBody): Promise<CountLabelRead> {
    const { data } = await http.post<unknown>(`/stock-count/executions/${id}/labels`, body)
    return countLabelReadEnvelope.parse(data).data
  },

  /** The labels of an item: the read ones and, in the open count, the expected ones not read. */
  async listItemLabels(id: string, itemId: string): Promise<CountLabel[]> {
    const { data } = await http.get<unknown>(`/stock-count/executions/${id}/items/${itemId}/labels`)
    return countLabelsEnvelope.parse(data).data
  },

  async removeItemLabel(id: string, itemId: string, portionId: string): Promise<void> {
    await http.delete(`/stock-count/executions/${id}/items/${itemId}/labels/${portionId}`)
  },

  async startExecution(id: string): Promise<Execution> {
    const { data } = await http.post<unknown>(`/stock-count/executions/${id}/start`)
    return executionEnvelope.parse(data).data
  },

  async submitExecution(id: string): Promise<Execution> {
    const { data } = await http.post<unknown>(`/stock-count/executions/${id}/submit`)
    return executionEnvelope.parse(data).data
  },

  async assignExecution(id: string, responsibleId: string): Promise<Execution> {
    const { data } = await http.post<unknown>(`/stock-count/executions/${id}/assign`, { responsible_id: responsibleId })
    return executionEnvelope.parse(data).data
  },

  async cancelExecution(id: string, reason: string): Promise<Execution> {
    const { data } = await http.post<unknown>(`/stock-count/executions/${id}/cancel`, { reason })
    return executionEnvelope.parse(data).data
  },

  // --- review and validation (Stock-Count 11) --------------------------------------------------

  /** Only the counted items, in their frozen position; 409 RESULT_NOT_AVAILABLE before the submission. */
  async getResult(id: string, filters: ResultFilters): Promise<Paginated<ResultItem>> {
    const { data } = await http.get<unknown>(`/stock-count/executions/${id}/result`, { params: toResultParams(filters) })
    const parsed = resultEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  /** Every item of one divergence (the moved ones, the divergent ones), in pages of 100. */
  async listAllResultItems(id: string, divergence: Divergence): Promise<ResultItem[]> {
    const items: ResultItem[] = []
    for (let page = 1; ; page += 1) {
      const { data } = await http.get<unknown>(`/stock-count/executions/${id}/result`, { params: { divergence, page, page_size: 100 } })
      const parsed = resultEnvelope.parse(data)
      items.push(...parsed.data)
      if (page >= parsed.meta.total_pages) return items
    }
  },

  /** The report of a validated count and the cycle it closes (Stock-Count 21 and 32, admin). */
  async getReport(id: string): Promise<CountReport> {
    const { data } = await http.get<unknown>(`/stock-count/executions/${id}/report`)
    return reportEnvelope.parse(data).data
  },

  /** The closed cycles inside a period of operational days, both ends included (Stock-Count 30 and 32, admin). */
  async getCmvCycles(start: string, end: string): Promise<CmvCycles> {
    const { data } = await http.get<unknown>('/stock-count/cmv', { params: { start, end } })
    return cmvCyclesEnvelope.parse(data).data
  },

  /** The cycle that ends at a closing, item by item (Stock-Count 30 and 32, admin). */
  async getCycle(executionId: string): Promise<CycleDetail> {
    const { data } = await http.get<unknown>(`/stock-count/cmv/cycles/${executionId}`)
    return cycleDetailEnvelope.parse(data).data
  },

  async getResultSummary(id: string): Promise<ResultSummary> {
    const { data } = await http.get<unknown>(`/stock-count/executions/${id}/result/summary`)
    return resultSummaryEnvelope.parse(data).data
  },

  /** The excluded items have their own block (Stock-Count 06 D11): up to 100. */
  async listExcludedItems(id: string): Promise<ExecutionItem[]> {
    const page = await this.listExecutionItems(id, { groupId: null, status: 'excluded', search: '', page: 1, pageSize: 100 })
    return page.data
  },

  async getItemLots(id: string, itemId: string): Promise<ItemLot[]> {
    const { data } = await http.get<unknown>(`/stock-count/executions/${id}/items/${itemId}/lots`)
    return lotsEnvelope.parse(data).data
  },

  async getItemRounds(id: string, itemId: string): Promise<Round[]> {
    const { data } = await http.get<unknown>(`/stock-count/executions/${id}/items/${itemId}/rounds`)
    return roundsEnvelope.parse(data).data
  },

  async excludeItem(id: string, itemId: string, body: ExcludeItemBody): Promise<ExecutionItem> {
    const { data } = await http.post<unknown>(`/stock-count/executions/${id}/items/${itemId}/exclude`, body)
    return itemEnvelope.parse(data).data
  },

  async requestRecount(id: string, itemId: string, body: RecountBody): Promise<ExecutionItem> {
    const { data } = await http.post<unknown>(`/stock-count/executions/${id}/items/${itemId}/recount`, body)
    return itemEnvelope.parse(data).data
  },

  /** Several items at once, one reason, all or none: the count goes back to in progress a single time. */
  async requestRecountBatch(id: string, body: RecountBatchBody): Promise<ExecutionItem[]> {
    const { data } = await http.post<unknown>(`/stock-count/executions/${id}/recount`, body)
    return itemListEnvelope.parse(data).data
  },

  /** What stops the validation and what only warns (admin, awaiting validation). */
  async getPendings(id: string): Promise<Pendings> {
    const { data } = await http.get<unknown>(`/stock-count/executions/${id}/pendings`)
    return pendingsEnvelope.parse(data).data
  },

  /** The pendings with the labels discarded so far (admin); nothing is written (Stock-Count 16, Revisão 12). */
  async previewPendings(id: string, discards: string[]): Promise<PendingsPreview> {
    const { data } = await http.post<unknown>(`/stock-count/executions/${id}/preview-pendings`, {
      discards: discards.map((portion_id) => ({ portion_id })),
    })
    return pendingsPreviewEnvelope.parse(data).data
  },

  async validateExecution(id: string, body: ValidateBody): Promise<Execution> {
    const { data } = await http.post<unknown>(`/stock-count/executions/${id}/validate`, body)
    return executionEnvelope.parse(data).data
  },

  /** Reverses a validated count (Stock-Count 17): the admin, with the password. */
  async reverseExecution(id: string, body: ReverseCountBody): Promise<Execution> {
    const { data } = await http.post<unknown>(`/stock-count/executions/${id}/reversal`, body)
    return executionEnvelope.parse(data).data
  },

  // --- result (Stock-Count 12) ---------------------------------------------------------------

  /** The trail, newest first: one page of 50. */
  async listExecutionEvents(id: string, page = 1): Promise<Paginated<ExecutionEvent>> {
    const { data } = await http.get<unknown>(`/stock-count/executions/${id}/events`, { params: { page, page_size: EVENTS_PAGE_SIZE } })
    const parsed = eventsEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  /** A correction: an ad hoc count linked to the completed one (admin). */
  async createCorrection(id: string, body: CorrectionBody): Promise<Execution> {
    const { data } = await http.post<unknown>(`/stock-count/executions/${id}/corrections`, body)
    return executionEnvelope.parse(data).data
  },
  /** A late count of a closing: the items it left unmeasured (admin, Stock-Count 29 §5). */
  async createLateCount(closingId: string, body: LateCountBody): Promise<Execution> {
    const { data } = await http.post<unknown>(`/stock-count/executions/${closingId}/late-counts`, body)
    return executionEnvelope.parse(data).data
  },
}
