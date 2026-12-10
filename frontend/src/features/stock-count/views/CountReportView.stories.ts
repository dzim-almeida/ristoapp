import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { REPORT_ROUTE_NAME, RESULT_ROUTE_NAME, stockCountKeys } from '../constants'
import { executionDetail, PARTIAL_REPORT, REPORT } from '../test-support/fixtures'
import type { CountReport } from '../schemas/report.schema'
import { STORY_VIEWPORTS } from '../test-support/test-utils'
import CountReportView from './CountReportView.vue'

function signIn(): void {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Carlos André', email: 'carlos@seurestaurante.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role: 'admin' },
  })
}

const meta = {
  title: 'StockCount/CountReportView',
  component: CountReportView,
  parameters: { layout: 'padded', viewport: { options: STORY_VIEWPORTS }, a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } } },
} satisfies Meta<typeof CountReportView>

export default meta
type Story = StoryObj<typeof meta>

function screen(report: CountReport): Story {
  return {
    decorators: [
      () => {
        signIn()
        const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
        client.setQueryData(stockCountKeys.report(report.execution.id), report)
        client.setQueryData(stockCountKeys.execution(report.execution.id), executionDetail({ status: 'completed' }))
        return {
          components: { BaseTooltipProvider },
          setup() {
            const router = useRouter()
            const empty = { render: () => null }
            if (!router.hasRoute(RESULT_ROUTE_NAME)) router.addRoute({ path: '/contagem/execucoes/:executionId/resultado', name: RESULT_ROUTE_NAME, component: empty })
            if (!router.hasRoute(REPORT_ROUTE_NAME)) router.addRoute({ path: '/contagem/execucoes/:executionId/relatorio', name: REPORT_ROUTE_NAME, component: empty })
            void router.replace({ name: REPORT_ROUTE_NAME, params: { executionId: report.execution.id } })
          },
          provide: { [VUE_QUERY_CLIENT]: client },
          template: '<BaseTooltipProvider><div class="mx-auto max-w-[1280px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

/** G01i-1 · the CMV of a closed cycle and the consumption by item. */
export const Completa = screen(REPORT)
/** §10.7 · a partial count: it closes no cycle (the layout waits for G02n). */
export const Parcial = screen(PARTIAL_REPORT)
/** §10.7 · the first closing: the CMV starts at the next one. */
export const PrimeiroFechamento = screen({ ...REPORT, cycle: null, cycle_status: 'first_closing' })
/** §10.7 · a closing with items without measurement. */
export const Incompleto = screen({ ...REPORT, cycle: null, cycle_status: 'incomplete' })
