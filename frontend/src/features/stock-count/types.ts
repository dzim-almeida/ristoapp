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
