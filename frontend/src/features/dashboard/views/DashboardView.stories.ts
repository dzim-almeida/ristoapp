import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { useRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import { ROUTES } from '../constants'
import { dashboardService } from '../service'
import {
  EMPTY_CMV, EMPTY_PERIODS, EMPTY_PURCHASES, FIVE_PRICES, FOUR_CYCLES, FOUR_CYCLES_IN_MONEY, MEAT_ITEMS, NOVEMBER_CHART, NOVEMBER_CMV, NOVEMBER_CMV_WITHOUT_SALES, NOVEMBER_PERIODS,
  NOVEMBER_PURCHASES, OPEN_CMV, OPEN_PERIODS, THREE_MONTHS,
} from '../test-support/fixtures' // prettier-ignore
import type { Cmv, DishChart, DishRow, GroupRef, ItemRow, Paginated, Periods, PriceRow, Purchases } from '../types'
import type { Results } from '../utils'
import DashboardView from './DashboardView.vue'

const meta = {
  title: 'Dashboard/DashboardView',
  component: DashboardView,
  parameters: { layout: 'fullscreen' },
} satisfies Meta<typeof DashboardView>

export default meta
type Story = StoryObj<typeof meta>

const answer = <T>(value: T | 'loading' | 'error') => async (): Promise<T> => {
  if (value === 'loading') return new Promise(() => {})
  if (value === 'error') throw new Error('story')
  return value
}

interface Answers {
  periods?: Periods | 'loading' | 'error'
  cmv?: Cmv | 'loading' | 'error'
  items?: Paginated<ItemRow> | 'loading' | 'error'
  dishes?: DishChart | 'loading' | 'error'
  purchases?: Purchases | 'loading' | 'error'
}

type Dish = [name: string, cost: string, cmv_percent: string, sold: number]
const dishRow = ([name, cost, cmv_percent, sold]: Dish, index: number): DishRow => ({
  kind: 'dish',
  id: `00000000-0000-4000-8000-0000000003${String(index).padStart(2, '0')}`,
  name,
  cost,
  cmv_percent,
  health: Number(cmv_percent) < 28 ? 'profitable' : Number(cmv_percent) > 35 ? 'alert' : 'balanced',
  sold: `${sold}.000`,
  estimated: false,
  issue: null,
})
/** The dishes of the November of the frames: more than the ones recorded from the backend. */
const DISHES: Dish[] = [
  ['Filé à parmegiana', '21.50', '34.7', 312], ['Hambúrguer da casa', '11.20', '28.7', 286], ['Batata frita', '1.60', '26.7', 262],
  ['Refrigerante', '2.90', '32.2', 240], ['Porção de mandioca', '5.40', '36.0', 208], ['Salada Caesar', '8.10', '23.8', 198],
  ['Caldo verde', '4.60', '16.4', 165], ['Picanha na chapa', '38.00', '38.8', 148], ['Espaguete ao sugo', '12.40', '29.5', 141],
  ['Frango grelhado', '10.30', '27.1', 140], ['Risoto de camarão', '27.40', '34.7', 121], ['Bruschetta', '7.90', '22.6', 118],
  ['Pudim', '3.80', '20.0', 92], ['Lasanha', '16.80', '33.6', 85], ['Moqueca de peixe', '31.20', '36.7', 60], ['Nhoque', '18.60', '32.1', 74],
  ['Camarão na moranga', '29.50', '39.9', 48], ['Lagosta grelhada', '44.00', '46.3', 12], ['Polenta', '5.90', '19.7', 88], ['Coxinha', '5.20', '18.6', 52],
] // prettier-ignore
const CHART: DishChart = { ...NOVEMBER_CHART, dishes: DISHES.map(dishRow), dishes_total: DISHES.length, out_of_chart: 3 }

const PURCHASES: Purchases = { ...NOVEMBER_PURCHASES, prices: FIVE_PRICES }

/** With the two cycles of October before it. */
const FRAME_1: Cmv = { ...NOVEMBER_CMV, results: FOUR_CYCLES }

/** The page over answers of its own: no story reaches an API. */
function screen({ periods = NOVEMBER_PERIODS, cmv = FRAME_1, items = MEAT_ITEMS, dishes = CHART, purchases = PURCHASES }: Answers = {}): Story {
  return {
    decorators: [
      () => ({
        components: { BaseTooltipProvider },
        setup() {
          const router = useRouter()
          for (const name of Object.values(ROUTES)) {
            if (!router.hasRoute(name)) router.addRoute({ path: `/story/${name}/:id*`, name, component: { render: () => null } })
          }
          Object.assign(dashboardService, { getPeriods: answer(periods), getCmv: answer(cmv), getItems: answer(items), getDishChart: answer(dishes), getPurchases: answer(purchases) })
        },
        provide: { [VUE_QUERY_CLIENT]: new QueryClient({ defaultOptions: { queries: { retry: false } } }) },
        template: '<BaseTooltipProvider><div class="min-h-screen bg-app-background p-4 sm:p-6 lg:p-8"><story /></div></BaseTooltipProvider>',
      }),
    ],
  }
}

/** Frame 1. */
export const November = screen()

const MANY: [string, string, string, GroupRef['kind'], number | null][] = [
  ['Carnes bovinas, suínas e aves resfriadas do açougue', '36500.00', '31.1', 'regular', 1],
  ['Bebidas alcoólicas e não alcoólicas do bar', '22400.00', '19.1', 'regular', 2],
  ['Vinhos importados da adega climatizada', '13600.00', '11.6', 'regular', 7],
  ['Secos e grãos', '12300.00', '10.5', 'regular', 5],
  ['Peixes e frutos do mar', '8900.00', '7.6', 'regular', 8],
  ['Laticínios e frios', '7900.00', '6.7', 'regular', 4],
  ['Hortifrúti', '5600.00', '4.8', 'regular', 3],
  ['Congelados', '4100.00', '3.5', 'regular', 6],
  ['Preparos', '3700.00', '3.2', 'preparations', null],
  ['Embalagens do delivery', '1700.00', '1.4', 'regular', 10],
  ['Padaria e confeitaria', '700.00', '0.6', 'removed', null],
]
const manyGroup = (index: number): GroupRef => {
  const [name, , , kind, color_position] = MANY[index]!
  return { id: `00000000-0000-4000-8000-0000000001${String(index).padStart(2, '0')}`, name, kind, color_position }
}
const FLOW = { ...NOVEMBER_CMV.groups!.rows[0]!, items: 9 }
const GROUP_FLOWS: [number, string, string, string, string, string][] = [
  [0, '38000.00', '92000.00', '36500.00', '93500.00', '43.2'],
  [1, '21000.00', '31000.00', '22400.00', '29600.00', '13.7'],
  [4, '9200.00', '27500.00', '8900.00', '27800.00', '12.8'],
  [6, '5100.00', '22300.00', '5600.00', '21800.00', '10.1'],
  [5, '7400.00', '15200.00', '7900.00', '14700.00', '6.8'],
]
/** Frame 4: eighty dishes, four of them at one point and some above 50%. */
const MANY_DISHES: Dish[] = [
  ['Bruschetta de tomate', '9.20', '22.0', 20], ['Caldo verde', '9.35', '22.1', 30], ['Pastel de queijo', '9.50', '22.2', 25], ['Bolinho de arroz', '9.65', '22.4', 10],
  ['Lagosta ao termidor com arroz de açafrão e legumes', '112.00', '58.0', 4], ['Bacalhau à lagareiro', '94.00', '62.5', 6], ['Polvo grelhado', '55.00', '51.2', 9], ['Porção de camarão', '12.00', '71.0', 160],
  ...Array.from({ length: 72 }, (_, index): Dish => [`Prato ${index + 9}`, (3 + ((index * 37) % 41)).toFixed(2), (11 + ((index * 53) % 330) / 10).toFixed(1), (index * 71) % 190]),
] // prettier-ignore
const MEAT = FIVE_PRICES.rows[0]!
const price = (index: number, name: string, previous_price: string, now: string, change_percent: string, difference: string, previous_date: string | null = null): PriceRow => ({
  ...MEAT, item: { id: `00000000-0000-4000-8000-0000000004${String(index).padStart(2, '0')}`, name }, previous_price, price: now, change_percent, difference, previous_date,
}) // prettier-ignore
const MONTHS_OF_YEAR: [string, string, string, string, string, string][] = [
  ['01', '108300.00', '17600.00', '30.2', '26.8', '11.2'], ['02', '109100.00', '17900.00', '30.6', '27.0', '11.8'], ['03', '110400.00', '18200.00', '31.0', '27.2', '12.3'],
  ['04', '111000.00', '18100.00', '30.8', '27.2', '11.7'], ['05', '112500.00', '18600.00', '31.4', '27.5', '12.4'], ['06', '113100.00', '18200.00', '31.2', '27.5', '11.9'],
  ['07', '113700.00', '19400.00', '31.9', '27.9', '12.6'], ['08', '114200.00', '20300.00', '31.6', '27.8', '12.0'], ['09', '116800.00', '21000.00', '31.5', '27.8', '11.8'],
  ['10', '115900.00', '24100.00', '31.8', '28.0', '12.1'], ['11', '117400.00', '33100.00', '32.3', '28.4', '12.2'],
] // prettier-ignore
/** Frame 4: the year has 22 cycles, one point per month. */
const ELEVEN_MONTHS: Results = {
  ...THREE_MONTHS,
  chart_by: 'month',
  cycles: [],
  months: MONTHS_OF_YEAR.map(([month, stock_value, cmv, cmv_percent, forecast_percent, above_forecast_percent]) => ({
    ...THREE_MONTHS.months[0]!, month: `2026-${month}`, stock_value, cmv, cmv_percent, forecast_percent, above_forecast_percent,
  })),
  total: { ...THREE_MONTHS.total, cycles: 22, cycles_with_revenue: 22, stock_value: '117400.00', cmv: '216500.00', cmv_percent: '31.5', above_forecast_percent: '12.1' },
} // prettier-ignore
const YEAR: Periods = {
  ...NOVEMBER_PERIODS,
  selected: { ...NOVEMBER_PERIODS.selected, period: 'year', first_month: '2026-01', last_month: '2026-12', year: 2026, start_day: '2025-12-28', cycles: 22 },
}
/** Frame 4: eleven groups with long names. */
export const ManyGroups = screen({
  dishes: { ...CHART, dishes: MANY_DISHES.map(dishRow), dishes_total: 80, out_of_chart: 14 },
  purchases: {
    prices: {
      comparison: { ...FIVE_PRICES.comparison, first_month: null, last_month: null, year: 2025 },
      total_items: 64,
      rows: [
        price(1, 'Filé mignon bovino resfriado sem cordão, em peças a vácuo', '61.0000', '68.4000', '12.1', '4580.00'), price(2, 'Camarão rosa médio limpo e congelado', '72.0000', '83.0000', '15.3', '2640.00'),
        price(3, 'Muçarela em barra', '33.2000', '38.0000', '14.5', '1960.00'), price(4, 'Tomate italiano extra selecionado', '5.8000', '8.1000', '39.7', '1580.00'), price(5, 'Azeite de oliva extravirgem português', '38.0000', '47.5000', '25.0', '1250.00'),
      ],
    },
    suppliers: {
      ...NOVEMBER_PURCHASES.suppliers!,
      total: '216200.00',
      rows: [['Frigorífico Boi Bom do Vale', '48200.00', '22.3'], ['Distribuidora Norte', '31700.00', '14.7'], ['Pescados do Litoral Sul', '26900.00', '12.4'], ['Hortifrúti Serra', '19400.00', '9.0'], ['Laticínios Vale', '15800.00', '7.3']].map(
        ([name, purchases_value, percent], index) => ({ ...NOVEMBER_PURCHASES.suppliers!.rows[index]!, supplier: { id: `00000000-0000-4000-8000-00000000050${index}`, name: name! }, purchases_value: purchases_value!, percent: percent! }),
      ),
      others: { suppliers: 37, purchases_value: '63900.00', percent: '29.6' },
      without_supplier: { suppliers: 0, purchases_value: '10300.00', percent: '4.8' },
      overpaid_value: '1840.00',
      overpaid_items_total: 14,
    },
  }, // prettier-ignore
  periods: YEAR,
  cmv: {
    ...NOVEMBER_CMV,
    results: ELEVEN_MONTHS,
    path: { sales: '148900.00', production: '41500.00', losses: '7600.00', adjustments: '4200.00', unexplained: '14300.00', total: '216500.00' },
    summary: { cmv: '216500.00', stock_value: '117400.00', purchases_value: '216200.00', losses_value: '7600.00' },
    groups: {
      ...NOVEMBER_CMV.groups!,
      rows: [
        ...GROUP_FLOWS.map(([index, opening_value, purchases_value, closing_value, cmv, cmv_percent]) => ({
          ...FLOW, group: manyGroup(index), opening_value, purchases_value, closing_value, cmv, cmv_percent,
        })), // prettier-ignore
        { ...NOVEMBER_CMV.groups!.rows[5]!, opening_value: '4200.00', produced_value: '41000.00', left_value: '41500.00', closing_value: '3700.00', cmv: '500.00', cmv_percent: '0.2' },
      ],
      others: { groups: 5, cmv: '28600.00', cmv_percent: '13.2' },
      total: { ...NOVEMBER_CMV.groups!.total, opening_value: '117700.00', purchases_value: '216200.00', closing_value: '117400.00', cmv: '216500.00' },
      outside: [0, 1, 2].map(() => NOVEMBER_CMV.groups!.outside[0]!),
      outside_purchases_value: '6800.00',
    },
    stock: {
      ...NOVEMBER_CMV.stock!,
      total: '117400.00',
      groups: MANY.map(([, value, percent], index) => ({ group: manyGroup(index), value, percent })),
    },
  },
})

const RECIPES: DishChart = { ...CHART, source: 'recipes', cycles_with_sales: 0, dishes: CHART.dishes.map((dish) => ({ ...dish, sold: null })) }
const COUNT = NOVEMBER_PERIODS.counts[1]!
/** Frame 14: less went out than what was recorded. */
export const NegativeRest = screen({
  cmv: { ...NOVEMBER_CMV, path: { ...NOVEMBER_CMV.path!, sales: '32700.00', unexplained: '-400.00' }, losses: { total: '0.00', causes: [] } },
})
const rowsOf = NOVEMBER_CMV.groups!.rows
/** Frame 14: a group with a negative CMV and another with a cost adjustment; open one to see an item with the same notice. */
export const NegativeGroup = screen({
  cmv: {
    ...NOVEMBER_CMV,
    groups: {
      ...NOVEMBER_CMV.groups!,
      rows: [
        ...rowsOf.slice(0, 3),
        { ...rowsOf[4]!, cost_adjustments_value: '300.00', cmv: '3800.00', cmv_percent: '10.2' },
        { ...rowsOf[3]!, purchases_value: '900.00', closing_value: '3400.00', cmv: '-400.00', cmv_percent: '-1.1' },
        rowsOf[5]!,
      ],
      total: { ...NOVEMBER_CMV.groups!.total, purchases_value: '38400.00', cost_adjustments_value: '300.00', closing_value: '21800.00', cmv: '37100.00' },
    },
  },
  items: {
    data: [
      ...MEAT_ITEMS.data,
      { ...MEAT_ITEMS.data[2]!, item: { id: '00000000-0000-4000-8000-000000000201', name: 'Peito de frango' } },
      { ...MEAT_ITEMS.data[0]!, item: { id: '00000000-0000-4000-8000-000000000202', name: 'Carne moída de segunda resfriada, em pacote de um quilo, para molhos e recheios' }, cmv: '-1440.00', cmv_percent: '-3.9' }],
    meta: { page: 1, page_size: 5, total_items: 18, total_pages: 4 },
  },
})
/** Frame 14: prices that went down, and one compared with the last purchase. */
export const PricesDown = screen({
  purchases: {
    ...PURCHASES,
    prices: {
      ...FIVE_PRICES,
      rows: [
        MEAT, price(1, 'Azeite extravirgem', '52.0000', '47.0000', '-9.6', '-210.00'), price(2, 'Farinha de trigo', '5.9000', '6.7000', '13.6', '96.00', '2026-09-12'),
        price(3, 'Batata', '5.6000', '4.8000', '-14.3', '-88.00'), price(4, 'Arroz agulhinha', '6.4000', '6.1000', '-4.7', '-27.00'),
      ],
    },
  },
}) // prettier-ignore
/** Frame 5. */
export const WithoutSales = screen({ dishes: RECIPES, cmv: { ...NOVEMBER_CMV_WITHOUT_SALES, results: FOUR_CYCLES_IN_MONEY, sales: { ...NOVEMBER_CMV_WITHOUT_SALES.sales!, status: 'never_posted' } } })

const LAST = FOUR_CYCLES.cycles[3]!
const NO_PERCENT = { cmv_percent: null, forecast_percent: null, above_forecast_percent: null }
const lastWithoutSales = (reasons: string[], extra: Partial<NonNullable<typeof LAST.sales>>): Cmv => ({
  ...NOVEMBER_CMV_WITHOUT_SALES,
  sales: { ...NOVEMBER_CMV.sales!, status: 'incomplete', reasons, missing_days_count: 4, ...extra },
  results: {
    ...FOUR_CYCLES,
    cycles: [...FOUR_CYCLES.cycles.slice(0, 3), { ...LAST, ...NO_PERCENT, sales: { ...LAST.sales!, reasons, ...extra } }],
    total: { ...FOUR_CYCLES.total, cycles_with_revenue: 1 },
  },
})
/** Frame 6: the sales of some days are missing. */
export const MissingSales = screen({ cmv: lastWithoutSales(['missing_days'], { missing_days: [{ start: '2026-11-30', end: '2026-12-03' }] }) })
/** Frame 6-1. */
export const CrossingPosting = screen({
  cmv: lastWithoutSales(['crossing_posting'], { crossing_postings: [{ id: LAST.count.id, code: 'VD-2026-004', period_start: '2026-12-01', period_end: '2026-12-06' }] }),
})
const LAST_CYCLE = {
  periods: { ...NOVEMBER_PERIODS, selected: { ...NOVEMBER_PERIODS.selected, period: 'last_cycle', first_month: null, last_month: null, start_day: '2026-11-09', cycles: 1 } },
  cmv: { ...NOVEMBER_CMV, results: { ...FOUR_CYCLES, cycles: [{ ...FOUR_CYCLES.cycles[2]!, previous: true }, LAST], total: { ...FOUR_CYCLES.total, cycles: 1, cycles_with_revenue: 1 } } },
} satisfies Answers
/** Frame 2. */
export const LastCycle = screen(LAST_CYCLE)
/** Frame 3. */
export const LastThreeMonths = screen({
  periods: { ...NOVEMBER_PERIODS, selected: { ...NOVEMBER_PERIODS.selected, period: 'last_3_months', first_month: '2026-09', start_day: '2026-08-31', cycles: 6 } },
  cmv: { ...NOVEMBER_CMV, results: THREE_MONTHS },
})
/** One every two weeks, from June to November. */
const TWELVE_CYCLES = Array.from({ length: 12 }, (_, index) => {
  const each = THREE_MONTHS.cycles[index % 6]!
  const day = (count: number): string => new Date(Date.UTC(2026, 5, 1 + 14 * count)).toISOString().slice(0, 10)
  return {
    ...each,
    ...(index === 7 && NO_PERCENT),
    ...([3, 4, 9].includes(index) && { cmv_percent: '27.1', above_forecast_percent: '-3.1' }),
    count: { ...each.count, id: `00000000-0000-4000-8000-0000000006${String(index).padStart(2, '0')}`, code: `CT-${String(index + 10).padStart(4, '0')}`, day: day(index + 1) },
    start_day: day(index),
    end_day: day(index + 1),
    days: 14,
    month: day(index + 1).slice(0, 7),
  }
})
/** The most cycles the chart takes, with the CMV under the forecast in some, and both notes. */
export const TwelveCycles = screen({
  cmv: {
    ...NOVEMBER_CMV,
    sales: { ...NOVEMBER_CMV.sales!, ignored_products: 2 },
    results: {
      ...THREE_MONTHS,
      cycles: TWELVE_CYCLES,
      // The last three of the frame, and the same again before them
      months: ['2026-06', '2026-07', '2026-08', '2026-09', '2026-10', '2026-11'].map((month, index) => ({ ...THREE_MONTHS.months[index % 3]!, month })),
      total: { ...THREE_MONTHS.total, cycles: 12, cycles_with_revenue: 11 },
    },
  },
})
const INCOMPLETE = { ...FOUR_CYCLES.cycles[2]!.count, missing_items: 3 }

/** Frame 14: sales missing and cycles left out. */
export const Alerts = screen({
  periods: {
    ...NOVEMBER_PERIODS,
    selected: {
      ...NOVEMBER_PERIODS.selected,
      excluded: [{ cycles: 2, start_day: '2026-10-26', end_day: '2026-12-03', counts: [{ id: COUNT.id, code: COUNT.code, day: COUNT.day, missing_items: 3 }] }],
    },
  },
  cmv: {
    ...NOVEMBER_CMV_WITHOUT_SALES,
    sales: { ...NOVEMBER_CMV.sales!, status: 'incomplete', reasons: ['missing_days'], missing_days_count: 4 },
    results: {
      ...FOUR_CYCLES,
      cycles: FOUR_CYCLES.cycles.map((each) =>
        each.previous ? each : { ...each, ...NO_PERCENT, cmv: null, stock_value: each.count.id === INCOMPLETE.id ? null : each.stock_value, excluded: true, sales: null, missing_at: INCOMPLETE },
      ),
    },
  },
})

/** Frame 7. */
export const OpenCycle = screen({ periods: OPEN_PERIODS, cmv: OPEN_CMV, dishes: { ...CHART, cycles: 1, cycles_with_sales: 1 } })
const NO_PURCHASES: Purchases = {
  prices: { ...FIVE_PRICES, comparison: { ...FIVE_PRICES.comparison, kind: 'previous_purchase', first_month: null, last_month: null }, rows: [], total_items: 0 },
  suppliers: { total: '0.00', rows: [], others: null, without_supplier: null, overpaid_value: null, overpaid_items_total: 0, top_overpaid: null },
}
/** Frame 9. */
export const NoCount = screen({
  periods: { ...OPEN_PERIODS, selected: { ...OPEN_PERIODS.selected, stage: 'no_count', start_day: null, first_count: null, last_count: null } },
  cmv: { ...OPEN_CMV, summary: { ...OPEN_CMV.summary, stock_value: null }, stock: null },
  dishes: { ...CHART, dishes: [], dishes_total: 0, out_of_chart: 1 },
  purchases: NO_PURCHASES,
})
export const EmptyMonth = screen({ periods: EMPTY_PERIODS, cmv: EMPTY_CMV, purchases: EMPTY_PURCHASES })
/** Frame 14. */
export const Loading = screen({ periods: 'loading', cmv: 'loading', dishes: 'loading', purchases: 'loading' })
export const PageError = screen({ periods: 'error' })
export const BlockErrors = screen({ cmv: 'error', dishes: 'error', purchases: 'error' })
