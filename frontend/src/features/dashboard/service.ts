import { http } from '@/shared/api/client'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'

import { cmvSchema } from './schemas/cmv.schema'
import { dishChartSchema, dishRowSchema } from './schemas/dishes.schema'
import { itemRowSchema } from './schemas/items.schema'
import { toPeriodParams } from './schemas/period-query.schema'
import { periodsSchema } from './schemas/periods.schema'
import { priceRowSchema, purchasesSchema, supplierRowSchema } from './schemas/purchases.schema'
import type {
  Cmv,
  DishChart,
  DishesFilters,
  DishRow,
  ItemRow,
  ItemsFilters,
  Paginated,
  PeriodChoice,
  Periods,
  PriceRow,
  PricesFilters,
  Purchases,
  SupplierRow,
  SuppliersFilters,
} from './types'

const periodsEnvelope = successEnvelope(periodsSchema)
const cmvEnvelope = successEnvelope(cmvSchema)
const dishChartEnvelope = successEnvelope(dishChartSchema)
const purchasesEnvelope = successEnvelope(purchasesSchema)
const itemsEnvelope = paginatedEnvelope(itemRowSchema)
const dishesEnvelope = paginatedEnvelope(dishRowSchema)
const pricesEnvelope = paginatedEnvelope(priceRowSchema)
const suppliersEnvelope = paginatedEnvelope(supplierRowSchema)

type Period = PeriodChoice | null
type Filters = ItemsFilters & DishesFilters & PricesFilters & SuppliersFilters

async function read(path: string, period: Period): Promise<unknown> {
  const { data } = await http.get<unknown>(`/dashboard/${path}`, { params: toPeriodParams(period) })
  return data
}

/** A list: only the filters in use, as the API names them. */
async function readPage(path: string, period: Period, filters: Partial<Omit<Filters, 'sort'>> & { sort?: string }): Promise<unknown> {
  const { search, groupId, outOfChart, direction, sort, page, pageSize } = filters
  const params = {
    ...toPeriodParams(period),
    ...(search?.trim() ? { search: search.trim() } : {}),
    ...(groupId ? { group_id: groupId } : {}),
    ...(outOfChart ? { out_of_chart: true } : {}),
    ...(direction ? { direction } : {}),
    ...(sort ? { sort } : {}),
    page,
    page_size: pageSize,
  }
  const { data } = await http.get<unknown>(`/dashboard/${path}`, { params })
  return data
}

/** One function per route of /dashboard, all of them only reads; each answer is checked against its schema. */
export const dashboardService = {
  getPeriods: async (period: Period): Promise<Periods> => periodsEnvelope.parse(await read('periods', period)).data,
  getCmv: async (period: Period): Promise<Cmv> => cmvEnvelope.parse(await read('cmv', period)).data,
  getDishChart: async (period: Period): Promise<DishChart> => dishChartEnvelope.parse(await read('dishes/chart', period)).data,
  getPurchases: async (period: Period): Promise<Purchases> => purchasesEnvelope.parse(await read('purchases', period)).data,

  async getItems(period: Period, filters: ItemsFilters): Promise<Paginated<ItemRow>> {
    const { data, meta } = itemsEnvelope.parse(await readPage('items', period, filters))
    return { data, meta }
  },
  async getDishes(period: Period, filters: DishesFilters): Promise<Paginated<DishRow>> {
    const { data, meta } = dishesEnvelope.parse(await readPage('dishes', period, filters))
    return { data, meta }
  },
  async getPrices(period: Period, filters: PricesFilters): Promise<Paginated<PriceRow>> {
    const { data, meta } = pricesEnvelope.parse(await readPage('prices', period, filters))
    return { data, meta }
  },
  async getSuppliers(period: Period, filters: SuppliersFilters): Promise<Paginated<SupplierRow>> {
    const { data, meta } = suppliersEnvelope.parse(await readPage('suppliers', period, filters))
    return { data, meta }
  },
}
