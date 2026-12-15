import type { z } from 'zod'

import type {
  executionOriginSchema,
  executionScopeSchema,
  executionStatusSchema,
  frequencySchema,
  modalitySchema,
  routineStatusSchema,
} from './schemas/common.schema'
import type { executionListSchema } from './schemas/execution.schema'
import type { groupItemSchema, groupListSchema, groupSchema } from './schemas/group.schema'
import type { groupFormItemSchema, groupFormSchema } from './schemas/group-form.schema'
import type { categoryOptionSchema, itemOptionSchema } from './schemas/item-option.schema'
import type { groupOptionSchema, overviewSchema, responsibleSchema } from './schemas/overview.schema'
import type { routineListSchema } from './schemas/routine.schema'
import type { routinePreviewSchema, routineSchema } from './schemas/routine-detail.schema'
import type { executionSchema } from './schemas/execution-detail.schema'
import type { selectionPreviewSchema } from './schemas/preview.schema'
import type { routineFormGroupSchema, routineFormSchema } from './schemas/routine-form.schema'
import type { adHocFormSchema } from './schemas/ad-hoc-form.schema'
import type { causeCodeSchema, itemLotSchema, resultItemSchema, resultSummarySchema } from './schemas/result.schema'
import type { roundSchema } from './schemas/round.schema'
import type { eventSchema } from './schemas/event.schema'
import type {
  baseUnitSchema,
  countLabelReadSchema,
  countLabelSchema,
  executionItemSchema,
  measurementSchema,
  packageSchema,
  unitSchema,
} from './schemas/item.schema'
import type { pendingSchema, pendingsPreviewSchema, pendingsSchema, unreadLabelSchema, warningSchema } from './schemas/pendings.schema'

export type Frequency = z.infer<typeof frequencySchema>
export type Modality = z.infer<typeof modalitySchema>
export type RoutineStatus = z.infer<typeof routineStatusSchema>
export type ExecutionStatus = z.infer<typeof executionStatusSchema>
export type ExecutionOrigin = z.infer<typeof executionOriginSchema>
export type ExecutionScope = z.infer<typeof executionScopeSchema>

export type Overview = z.infer<typeof overviewSchema>
export type GroupOption = z.infer<typeof groupOptionSchema>
export type Responsible = z.infer<typeof responsibleSchema>
export type RoutineListEntry = z.infer<typeof routineListSchema>
export type ExecutionListEntry = z.infer<typeof executionListSchema>
export type Routine = z.infer<typeof routineSchema>
export type RoutinePreview = z.infer<typeof routinePreviewSchema>
export type Execution = z.infer<typeof executionSchema>
export type SelectionPreview = z.infer<typeof selectionPreviewSchema>
export type RoutineFormGroup = z.infer<typeof routineFormGroupSchema>
export type RoutineFormValues = z.input<typeof routineFormSchema>
export type AdHocFormValues = z.input<typeof adHocFormSchema>
export type GroupListEntry = z.infer<typeof groupListSchema>
export type Group = z.infer<typeof groupSchema>
export type GroupItem = z.infer<typeof groupItemSchema>
export type ItemOption = z.infer<typeof itemOptionSchema>
export type CategoryOption = z.infer<typeof categoryOptionSchema>
export type GroupFormValues = z.input<typeof groupFormSchema>
export type GroupFormItem = z.infer<typeof groupFormItemSchema>
/** "Tipo" of the add items dialog (§9.4). */
export type ItemTypeFilter = 'raw' | 'resale' | 'semi_prepared'

/** What the badge of a routine says, derived from its status and open execution (§8). */
export type RoutineSituation = 'scheduled' | 'in_progress' | 'awaiting_validation' | 'paused'
export type ExecutionStatusFilter = ExecutionStatus
export type ExecutionOriginFilter = ExecutionOrigin
export type PeriodPreset = 'today' | 'week' | 'month' | 'last-30'
export type OverviewTab = 'routines' | 'executions'

export interface RoutinesFilters {
  search: string
  groupId: string | null
  frequency: Frequency | null
  responsibleId: string | null
  situation: RoutineSituation | null
  page: number
}

export interface ExecutionsFilters {
  search: string
  origin: ExecutionOriginFilter | null
  responsibleId: string | null
  status: ExecutionStatusFilter | null
  period: PeriodPreset | null
  page: number
}

/** The tab and its filters, read from the URL (§8): only the open tab carries filters. */
export interface OverviewFilters {
  tab: OverviewTab
  routines: RoutinesFilters
  executions: ExecutionsFilters
}

/** Query of GET /executions: the period already turned into days. */
export interface ExecutionsQuery extends Omit<ExecutionsFilters, 'period'> {
  dateFrom: string | null
  dateTo: string | null
  /** The history of one routine (Stock-Count 09). */
  routineId?: string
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

export type GroupStatusFilter = 'active' | 'inactive'

export interface GroupsFilters {
  search: string
  categoryId: string | null
  status: GroupStatusFilter | null
  page: number
}

export interface ItemSearch {
  search: string
  categoryId: string | null
  type: ItemTypeFilter | null
}

/** Filters of the history of a routine (Stock-Count 09 §8). */
export type HistoryPeriod = 'last-30' | 'last-90' | 'all'
export interface HistoryFilters {
  period: HistoryPeriod
  responsibleId: string | null
  status: ExecutionStatus | null
  page: number
}

// --- progress and measurement (Stock-Count 10) -----------------------------------------------------

export type Unit = z.infer<typeof unitSchema>
export type BaseUnit = z.infer<typeof baseUnitSchema>
/** ItemOut or ItemOpenOut: `expected` only in the open count. */
export type ExecutionItem = z.infer<typeof executionItemSchema>
export type CountLabel = z.infer<typeof countLabelSchema>
export type CountLabelRead = z.infer<typeof countLabelReadSchema>
export type Measurement = z.infer<typeof measurementSchema>
export type ItemPackage = z.infer<typeof packageSchema>
export type GroupProgress = Execution['groups'][number]
export type ExecutionProgress = Execution['progress']
/** The autosave of one item (§9.5). */
export type SaveState = 'idle' | 'dirty' | 'saving' | 'saved' | 'error' | 'conflict'
export type ItemBadge = 'counted' | 'pending' | 'zero' | 'excluded'
export type GroupStatus = 'pending' | 'partial' | 'complete'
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
