// Bodies and query parameters of the /stock-count requests: only the filters in use are sent.
import { ITEM_SEARCH_SIZE, PAGE_SIZE } from '@/features/stock-count/constants'
import type { SelectionBody } from '@/features/stock-count/schemas/ad-hoc-form.schema'
import type { RoutineBody } from '@/features/stock-count/schemas/routine-form.schema'
import type {
  ExecutionsQuery,
  GroupsFilters,
  ItemSearch,
  ItemsQuery,
  ResultFilters,
  RoutinesFilters,
} from '@/features/stock-count/types'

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
