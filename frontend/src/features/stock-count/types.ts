import type { z } from 'zod'

import type {
  executionOriginSchema,
  executionScopeSchema,
  executionStatusSchema,
  modalitySchema,
} from './schemas/common.schema'
import type { executionListSchema } from './schemas/execution.schema'
import type { itemGroupOptionSchema, itemOptionSchema } from './schemas/item-option.schema'
import type { overviewSchema, responsibleSchema } from './schemas/overview.schema'
import type { executionSchema } from './schemas/execution-detail.schema'
import type { selectionPreviewSchema } from './schemas/preview.schema'
import type { newCountFormSchema } from './schemas/new-count-form.schema'
import type { causeCodeSchema, itemLotSchema, resultItemSchema, resultSummarySchema } from './schemas/result.schema'
import type { roundSchema } from './schemas/round.schema'
import type { eventSchema } from './schemas/event.schema'
import type {
  baseUnitSchema,
  countLabelReadSchema,
  countLabelSchema,
  cookItemSchema,
  executionItemSchema,
  measurementSchema,
  packageSchema,
  unitSchema,
} from './schemas/item.schema'
import type { cookCardSchema, cookExecutionListSchema, cookExecutionSchema } from './schemas/cook.schema'
import type { pendingSchema, pendingsPreviewSchema, pendingsSchema, unreadLabelSchema, warningSchema } from './schemas/pendings.schema'

export type Modality = z.infer<typeof modalitySchema>
export type ExecutionStatus = z.infer<typeof executionStatusSchema>
export type ExecutionOrigin = z.infer<typeof executionOriginSchema>
export type ExecutionScope = z.infer<typeof executionScopeSchema>

export type Overview = z.infer<typeof overviewSchema>
export type Responsible = z.infer<typeof responsibleSchema>
export type ExecutionListEntry = z.infer<typeof executionListSchema>
export type Execution = z.infer<typeof executionSchema>
export type SelectionPreview = z.infer<typeof selectionPreviewSchema>
export type NewCountFormValues = z.input<typeof newCountFormSchema>
export type ItemOption = z.infer<typeof itemOptionSchema>
export type ItemGroupOption = z.infer<typeof itemGroupOptionSchema>
/** "Tipo" of the add items dialog (§9.4). */
export type ItemTypeFilter = 'raw' | 'resale' | 'semi_prepared'

export type ExecutionStatusFilter = ExecutionStatus
export type ExecutionOriginFilter = ExecutionOrigin
export type PeriodPreset = 'today' | 'week' | 'month' | 'last-30'

export interface ExecutionsFilters {
  search: string
  origin: ExecutionOriginFilter | null
  responsibleId: string | null
  status: ExecutionStatusFilter | null
  period: PeriodPreset | null
  page: number
}

/** Query of GET /executions: the period already turned into days. */
export interface ExecutionsQuery extends Omit<ExecutionsFilters, 'period'> {
  dateFrom: string | null
  dateTo: string | null
}

export interface PaginationMeta {
  page: number
  page_size: number
  total_items: number
  total_pages: number
}

export interface Paginated<T> {
  data: T[]
  meta: PaginationMeta
}

export interface ItemSearch {
  search: string
  categoryId: string | null
  type: ItemTypeFilter | null
}

// --- progress and measurement (Stock-Count 10) -----------------------------------------------------

export type Unit = z.infer<typeof unitSchema>
export type BaseUnit = z.infer<typeof baseUnitSchema>
/** ItemOut or ItemOpenOut: `expected` only in the open count. */
export type ExecutionItem = z.infer<typeof executionItemSchema>
/** The item as the cook reads it: no expected balance and no other open counts (Stock-Count 57). */
export type CookItem = z.infer<typeof cookItemSchema>
export type CountLabel = z.infer<typeof countLabelSchema>
export type CountLabelRead = z.infer<typeof countLabelReadSchema>
export type Measurement = z.infer<typeof measurementSchema>
export type ItemPackage = z.infer<typeof packageSchema>
/** A card of the count: the frozen item group with its responsible and submission (Stock-Count 56). */
export type Card = Execution['groups'][number]
export type CookCard = z.infer<typeof cookCardSchema>
export type CookExecutionListEntry = z.infer<typeof cookExecutionListSchema>
export type CookExecution = z.infer<typeof cookExecutionSchema>
/** The same shape as `Card`: the name the progress code used before the cards. */
export type GroupProgress = Card
export type ExecutionProgress = Execution['progress']
/** The autosave of one item (§9.5). */
export type SaveState = 'idle' | 'dirty' | 'saving' | 'saved' | 'error' | 'conflict'
export type ItemBadge = 'counted' | 'pending' | 'zero' | 'excluded'
export type GroupStatus = 'pending' | 'partial' | 'complete'
/** The state of a card: pending, partial or counted by the progress; submitted wins (decision 194). */
export type CardState = 'pending' | 'partial' | 'counted' | 'submitted'
export type ItemsTab = 'all' | 'pending' | 'counted'

/** The items of the measurement screen, kept in the URL (§8). */
export interface ItemsFilters {
  tab: ItemsTab
  search: string
  page: number
}

/** Query of GET /executions/{id}/items. */
export interface ItemsQuery {
  groupId: string | null
  status: 'pending' | 'counted' | 'excluded' | null
  search: string
  page: number
  pageSize: number
}

// --- review and validation (Stock-Count 11) -----------------------------------------------------------

export type CauseCode = z.infer<typeof causeCodeSchema>
/** The value fields are optional: absent for the stockist (D3). */
export type ResultItem = z.infer<typeof resultItemSchema>
export type ResultSummary = z.infer<typeof resultSummarySchema>
export type ItemLot = z.infer<typeof itemLotSchema>
export type Round = z.infer<typeof roundSchema>
export type Pending = z.infer<typeof pendingSchema>
export type CountWarning = z.infer<typeof warningSchema>
export type Pendings = z.infer<typeof pendingsSchema>
export type PendingsPreview = z.infer<typeof pendingsPreviewSchema>
/** A label not found, still in stock: discarded or left without a reading (Q4C, decision 154). */
export type UnreadLabel = z.infer<typeof unreadLabelSchema>
export type Divergence = 'all' | 'shortage' | 'surplus' | 'zero' | 'moved' | 'no_cost'

/** The filters of the result, kept in the URL (§8). */
export interface ResultFilters {
  search: string
  groupId: string | null
  divergence: Divergence
  page: number
}

// --- result (Stock-Count 12) ---------------------------------------------------------------------

export type ExecutionEvent = z.infer<typeof eventSchema>
/** The result by role (D1): the admin sees values and causes; the stockist reads. */
export type ResultMode = 'admin' | 'read-only'
export interface TimelineEntry {
  id: string
  time: string
  title: string
  actor: string
  detail: string
}

/** The color band of an accuracy (Stock-Count 14 §6.4). */
export type AccuracyBand = 'good' | 'attention' | 'low' | 'critical'
