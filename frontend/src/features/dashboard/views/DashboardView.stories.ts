import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { useRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import { ROUTES } from '../constants'
import { dashboardService } from '../service'
import { EMPTY_CMV, EMPTY_PERIODS, NOVEMBER_CMV, NOVEMBER_CMV_WITHOUT_SALES, NOVEMBER_PERIODS, OPEN_CMV, OPEN_PERIODS } from '../test-support/fixtures'
import type { Cmv, GroupRef, Periods } from '../types'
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
}

/** The page over answers of its own: no story reaches an API. */
function screen({ periods = NOVEMBER_PERIODS, cmv = NOVEMBER_CMV }: Answers = {}): Story {
  return {
    decorators: [
      () => ({
        components: { BaseTooltipProvider },
        setup() {
          const router = useRouter()
          for (const name of Object.values(ROUTES)) {
            if (!router.hasRoute(name)) router.addRoute({ path: `/story/${name}/:id*`, name, component: { render: () => null } })
          }
          Object.assign(dashboardService, { getPeriods: answer(periods), getCmv: answer(cmv) })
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
/** Frame 4: eleven groups with long names. */
export const ManyGroups = screen({
  cmv: {
    ...NOVEMBER_CMV,
    path: { sales: '148900.00', production: '41500.00', losses: '7600.00', adjustments: '4200.00', unexplained: '14300.00', total: '216500.00' },
    summary: { cmv: '216500.00', stock_value: '117400.00', purchases_value: '216200.00', losses_value: '7600.00' },
    stock: {
      ...NOVEMBER_CMV.stock!,
      total: '117400.00',
      groups: MANY.map(([name, value, percent, kind, color_position], index) => ({
        group: { id: `00000000-0000-4000-8000-0000000001${String(index).padStart(2, '0')}`, name, kind, color_position },
        value,
        percent,
      })),
    },
  },
})

const COUNT = NOVEMBER_PERIODS.counts[1]!
/** Frame 14: less went out than what was recorded. */
export const NegativeRest = screen({
  cmv: { ...NOVEMBER_CMV, path: { ...NOVEMBER_CMV.path!, sales: '32700.00', unexplained: '-400.00' }, losses: { total: '0.00', causes: [] } },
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
