import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { ref } from 'vue'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { REPORT_ROUTE_NAME, RESULT_ROUTE_NAME, stockCountKeys } from '../constants'
import { COUNT_REPORT_ITEMS, COUNT_REPORT_SUMMARY, executionDetail, PARTIAL_REPORT, REPORT, validatedCount } from '../test-support/fixtures'
import type { CountReport } from '../schemas/report.schema'
import { onViewport, STORY_VIEWPORTS } from '../test-support/test-utils'
import type { ExecutionListEntry, ResultItem, ResultSummary } from '../types'
import { previousCounts } from '../utils'
import CountReportView from './CountReportView.vue'

function signIn(): void {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Carlos André', email: 'carlos@seurestaurante.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role: 'admin', is_owner: false },
  })
}

const meta = {
  title: 'StockCount/CountReportView',
  component: CountReportView,
  parameters: { layout: 'padded', viewport: { options: STORY_VIEWPORTS }, a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } } },
} satisfies Meta<typeof CountReportView>

export default meta
type Story = StoryObj<typeof meta>

interface ScreenData {
  report?: CountReport
  items?: ResultItem[]
  summary?: ResultSummary
  history?: ExecutionListEntry[]
  tab?: 'ciclo'
}

const HISTORY = [
  validatedCount(1, '71.4'),
  validatedCount(5, '64'),
  validatedCount(8, '78.57'),
  validatedCount(12, '82.1'),
  validatedCount(15, '80'),
  validatedCount(19, '90.5'),
  validatedCount(22, '26.5'),
]

function screen({ report = REPORT, items = COUNT_REPORT_ITEMS, summary = COUNT_REPORT_SUMMARY, history = HISTORY, tab }: ScreenData = {}): Story {
  return {
    decorators: [
      () => {
        signIn()
        const id = report.execution.id
        const detail = executionDetail({
          name: 'Estoque geral de novembro',
          display_name: 'Estoque geral de novembro',
          status: 'completed',
          completeness: report.completeness,
          cut_at: report.cut_at,
          accuracy: summary.accuracy,
        })
        const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
        client.setQueryData(stockCountKeys.report(id), report)
        client.setQueryData(stockCountKeys.execution(id), detail)
        client.setQueryData(stockCountKeys.resultSummary(id), summary)
        client.setQueryData(stockCountKeys.resultItems(id, 'all'), items)
        client.setQueryData(stockCountKeys.previousCounts(id), previousCounts(detail, history))
        return {
          components: { BaseTooltipProvider },
          setup() {
            const router = useRouter()
            const empty = { render: () => null }
            if (!router.hasRoute(RESULT_ROUTE_NAME)) router.addRoute({ path: '/contagem/execucoes/:executionId/resultado', name: RESULT_ROUTE_NAME, component: empty })
            if (!router.hasRoute(REPORT_ROUTE_NAME)) router.addRoute({ path: '/contagem/execucoes/:executionId/relatorio', name: REPORT_ROUTE_NAME, component: empty })
            // The view links to the result by the id of the route: it waits for the navigation
            const ready = ref(false)
            void router.replace({ name: REPORT_ROUTE_NAME, params: { executionId: id }, query: tab ? { aba: tab } : {} }).then(() => (ready.value = true))
            return { ready }
          },
          provide: { [VUE_QUERY_CLIENT]: client },
          template: '<BaseTooltipProvider><div class="mx-auto max-w-[1280px] bg-app-background p-4 sm:p-8"><story v-if="ready" /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

/** Stock-Count 67 · the tab "Contagem" of a count that closes a cycle. */
export const Completa = screen()
export const CompletaCelular = onViewport(screen(), 'phone')
export const CompletaTablet = onViewport(screen(), 'tablet')
/** G01i-1 · the CMV of a closed cycle and the consumption by item. */
export const Ciclo = screen({ tab: 'ciclo' })
/** §10.7 · the first closing: the CMV starts at the next one. */
export const PrimeiroFechamento = screen({ report: { ...REPORT, cycle: null, cycle_status: 'first_closing' }, tab: 'ciclo' })
/** §10.7 · a closing with items without measurement. */
export const Incompleto = screen({ report: { ...REPORT, cycle: null, cycle_status: 'incomplete' }, tab: 'ciclo' })
/** G02n · a partial count: no tabs, the notice and the consumption of the counted items below the blocks. */
export const Parcial = screen({ report: PARTIAL_REPORT, history: HISTORY.map((count) => ({ ...count, completeness: 'partial' as const })) })
/** Stock-Count 67 · no difference, no count before it and nothing produced or lost. */
export const TudoBateu = screen({
  report: { ...REPORT, items: [] },
  items: COUNT_REPORT_ITEMS.map((item) => ({ ...item, difference: '0.000', estimated_value: '0.00', cost_missing: false, recount_count: 0 })),
  summary: { ...COUNT_REPORT_SUMMARY, accuracy: '100.00', items_with_difference: 0, items_without_difference: 10, shortage_count: 0, surplus_count: 0, shortage_value: '0.00', surplus_value: '0.00', net_value: '0.00', items_without_cost: 0 },
  history: [],
})
