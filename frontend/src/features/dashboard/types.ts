import type { z } from 'zod'

import type { cmvSchema } from './schemas/cmv.schema'
import type { countRefSchema, flowSchema, groupRefSchema, incompleteCountSchema } from './schemas/common.schema'
import type { dishChartSchema, dishRowSchema } from './schemas/dishes.schema'
import type { itemRowSchema } from './schemas/items.schema'
import type { periodsSchema, selectedPeriodSchema } from './schemas/periods.schema'
import type { priceRowSchema, purchasesSchema, supplierRowSchema } from './schemas/purchases.schema'

export type CountRef = z.infer<typeof countRefSchema>
export type IncompleteCount = z.infer<typeof incompleteCountSchema>
export type GroupRef = z.infer<typeof groupRefSchema>
export type Flow = z.infer<typeof flowSchema>

export type Periods = z.infer<typeof periodsSchema>
export type SelectedPeriod = z.infer<typeof selectedPeriodSchema>
export type CountOption = Periods['counts'][number]

export type Cmv = z.infer<typeof cmvSchema>
export type ItemRow = z.infer<typeof itemRowSchema>
export type DishRow = z.infer<typeof dishRowSchema>
export type DishChart = z.infer<typeof dishChartSchema>
export type Purchases = z.infer<typeof purchasesSchema>
export type PriceRow = z.infer<typeof priceRowSchema>
export type SupplierRow = z.infer<typeof supplierRowSchema>
export type Unit = PriceRow['unit']

/** A page of a list, as the API sends it. */
export interface Paginated<T> {
  data: T[]
  meta: { page: number; page_size: number; total_items: number; total_pages: number }
}

/** A period someone chose. Without one (null) the API answers the last cycle, or the open one. */
export type PeriodChoice =
  | { period: 'last_cycle' | 'last_3_cycles' | 'last_3_months' | 'open' }
  | { period: 'custom'; firstCountId: string; lastCountId: string }
  | { period: 'month'; month: string }
  | { period: 'year'; year: number }

/** The same as the API names it. */
export interface PeriodParams {
  period?: PeriodChoice['period']
  first_count_id?: string
  last_count_id?: string
  month?: string
  year?: number
}

interface ListFilters<Sort extends string> {
  search?: string
  sort?: Sort
  page: number
  pageSize: number
}

export interface ItemsFilters extends ListFilters<'-cmv' | 'cmv' | '-closing_value' | '-purchases_value' | 'name'> {
  groupId?: string
}
export interface DishesFilters extends ListFilters<'-cmv_percent' | 'cmv_percent' | '-cost' | '-sold' | 'name'> {
  outOfChart?: boolean
}
export interface PricesFilters extends ListFilters<'-difference' | '-change_percent' | 'change_percent' | 'name'> {
  direction?: 'up' | 'down'
}
export type SuppliersFilters = ListFilters<'-purchases_value' | '-overpaid_value' | 'name'>
