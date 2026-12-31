import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { useRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import { ROUTES } from '../constants'
import { dashboardService } from '../service'
import { EMPTY_CMV, EMPTY_PERIODS, MEAT_ITEMS, NOVEMBER_CMV, NOVEMBER_CMV_WITHOUT_SALES, NOVEMBER_PERIODS, OPEN_CMV, OPEN_PERIODS } from '../test-support/fixtures'
import type { Cmv, GroupRef, ItemRow, Paginated, Periods } from '../types'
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
}

/** The page over answers of its own: no story reaches an API. */
function screen({ periods = NOVEMBER_PERIODS, cmv = NOVEMBER_CMV, items = MEAT_ITEMS }: Answers = {}): Story {
  return {
    decorators: [
      () => ({
        components: { BaseTooltipProvider },
        setup() {
          const router = useRouter()
          for (const name of Object.values(ROUTES)) {
            if (!router.hasRoute(name)) router.addRoute({ path: `/story/${name}/:id*`, name, component: { render: () => null } })
          }
          Object.assign(dashboardService, { getPeriods: answer(periods), getCmv: answer(cmv), getItems: answer(items) })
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
/** Frame 4: eleven groups with long names. */
export const ManyGroups = screen({
  cmv: {
    ...NOVEMBER_CMV,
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
/** Frame 6-1. */
export const WithoutSales = screen({ cmv: { ...NOVEMBER_CMV_WITHOUT_SALES, sales: { ...NOVEMBER_CMV_WITHOUT_SALES.sales!, status: 'never_posted' } } })

/** Frame 6 with the notice of frame 14: sales missing and cycles left out. */
export const Alerts = screen({
  periods: {
    ...NOVEMBER_PERIODS,
    selected: {
      ...NOVEMBER_PERIODS.selected,
      excluded: [{ cycles: 2, start_day: '2026-10-26', end_day: '2026-12-03', counts: [{ id: COUNT.id, code: COUNT.code, day: COUNT.day, missing_items: 3 }] }],
    },
  },
  cmv: { ...NOVEMBER_CMV_WITHOUT_SALES, sales: { ...NOVEMBER_CMV.sales!, status: 'incomplete', reasons: ['missing_days'], missing_days_count: 4 } },
})

/** Frame 7. */
export const OpenCycle = screen({ periods: OPEN_PERIODS, cmv: OPEN_CMV })
/** Frame 9. */
export const NoCount = screen({
  periods: { ...OPEN_PERIODS, selected: { ...OPEN_PERIODS.selected, stage: 'no_count', start_day: null, first_count: null, last_count: null } },
  cmv: { ...OPEN_CMV, summary: { ...OPEN_CMV.summary, stock_value: null }, stock: null },
})
export const EmptyMonth = screen({ periods: EMPTY_PERIODS, cmv: EMPTY_CMV })
/** Frame 14. */
export const Loading = screen({ periods: 'loading', cmv: 'loading' })
export const PageError = screen({ periods: 'error' })
export const BlockErrors = screen({ cmv: 'error' })
