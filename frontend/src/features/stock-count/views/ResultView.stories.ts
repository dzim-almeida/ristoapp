import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { expect, userEvent, within } from 'storybook/test'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'

import { OVERVIEW_ROUTE_NAME, RESULT_ROUTE_NAME, stockCountKeys } from '../constants'
import { EVENTS, executionInProgress, executionItem, page, RESPONSIBLES, RESULT_ITEMS, RESULT_SUMMARY, SALES_STATUS } from '../fixtures'
import { LATER_ROUTES, onViewport, STORY_VIEWPORTS } from '../test-utils'
import type { Execution, ResultItem } from '../types'
import ResultView from './ResultView.vue'

const now = new Date()
const ago = (minutes: number) => new Date(now.getTime() - minutes * 60_000).toISOString()
const COMPLETED = executionInProgress({
  status: 'completed',
  started_at: ago(150),
  submitted_at: ago(60),
  validated_at: ago(10),
  validated_by_name: 'Carlos André',
  progress: { total: 15, counted: 14, pending: 0, excluded: 1 },
})
const VALIDATED_EVENT = { ...EVENTS[0]!, event_type: 'validated', reason: null, details: { items: 14, lines: 18, purchases_attested: true } }
const REVERSED = {
  ...COMPLETED,
  reversed_at: ago(5),
  reversed_by_name: 'Carlos André',
  reversal_reason: 'Contagem feita no depósito errado.',
}
const REVERSED_EVENT = { ...EVENTS[0]!, id: '0a0a0a0a-0a0a-4a0a-8a0a-0a0a0a0a0a0a', event_type: 'reversed', reason: 'Contagem feita no depósito errado.', details: { items: 14, lines: 18 } }
const READ_ITEMS = RESULT_ITEMS.map(({ estimated_value: _value, cost_missing: _cost, ...item }) => item as ResultItem)
const { shortage_value: _a, surplus_value: _b, net_value: _c, items_without_cost: _d, ...READ_SUMMARY } = RESULT_SUMMARY
const EXCLUDED = executionItem({
  id: '9e0f1a2b-3c4d-4e5f-8a6b-7c8d9e0f1a2b',
  status: 'excluded',
  item: { ...executionItem().item, name: 'Água com Gás 500 ml' },
  excluded: { reason: 'Garrafa quebrada, item descontinuado.', by: 'Carlos André', at: ago(90) },
})
const STOCKIST = { id: '1b2c3d4e-5f60-4a7b-8c9d-0e1f2a3b4c5d', name: 'Marcos Silva' }

function filledClient(execution: Execution, role: Role): QueryClient {
  const admin = role === 'admin'
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  client.setQueryData(stockCountKeys.execution(execution.id), execution)
  client.setQueryData(stockCountKeys.result(execution.id, { search: '', groupId: null, divergence: 'all', page: 1 }), page(admin ? RESULT_ITEMS : READ_ITEMS, { total_items: 14 }))
  client.setQueryData(stockCountKeys.resultSummary(execution.id), admin ? RESULT_SUMMARY : READ_SUMMARY)
  client.setQueryData(stockCountKeys.excluded(execution.id), [EXCLUDED])
  // The trail of a validated count opens with the write-off, and the one of a reversed count with the reversal
  const trail = [...(execution.reversed_at ? [REVERSED_EVENT] : []), ...(execution.validated_at ? [VALIDATED_EVENT] : []), ...EVENTS.slice(1)]
  client.setQueryData(stockCountKeys.events(execution.id), page(trail.map((event, index) => ({ ...event, created_at: ago(5 + index * 30) }))))
  client.setQueryData(stockCountKeys.allItems(execution.id), [])
  client.setQueryData(stockCountKeys.salesStatus, { ...SALES_STATUS, posted_until: now.toISOString().slice(0, 10) })
  client.setQueryData(stockCountKeys.responsibles, RESPONSIBLES)
  client.setQueryData(stockCountKeys.resultItems(execution.id, 'all'), RESULT_ITEMS)
  return client
}

function signIn(role: Role): void {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: role === 'admin' ? { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Carlos André', email: 'carlos@seurestaurante.com' } : { ...STOCKIST, email: 'marcos@seurestaurante.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role },
  })
}

const meta = {
  title: 'StockCount/ResultView',
  component: ResultView,
  parameters: { layout: 'padded', viewport: { options: STORY_VIEWPORTS }, a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } } },
} satisfies Meta<typeof ResultView>

export default meta
type Story = StoryObj<typeof meta>

function screen(execution: Execution, role: Role = 'admin'): Story {
  return {
    decorators: [
      () => {
        signIn(role)
        return {
          components: { BaseTooltipProvider },
          setup() {
            const router = useRouter()
            if (!router.hasRoute(OVERVIEW_ROUTE_NAME)) router.addRoute({ path: '/contagem', name: OVERVIEW_ROUTE_NAME, component: { render: () => null } })
            if (!router.hasRoute('movimentacoes')) router.addRoute({ path: '/movimentacoes', name: 'movimentacoes', component: { render: () => null } })
            for (const route of LATER_ROUTES) if (!router.hasRoute(route.name!)) router.addRoute(route)
            void router.replace({ name: RESULT_ROUTE_NAME, params: { executionId: execution.id } })
          },
          provide: { [VUE_QUERY_CLIENT]: filledClient(execution, role) },
          template: '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

/** Frame 23 · the completed result of the admin. */
export const ConcluidaAdmin = screen(COMPLETED)
/** Frame 23-1 · a count already corrected. */
export const JaCorrigida = screen({ ...COMPLETED, corrected_by: { id: '6b7c8d9e-0f1a-4b2c-8d3e-4f5a6b7c8d9e', code: 'CT-0032' } })
/** Frame 24 · the stockist after the submission. */
export const Estoquista = screen({ ...COMPLETED, status: 'awaiting_validation', validated_at: null, validated_by_name: null, responsible: STOCKIST }, 'stockist')
/** §9.5 · the correction dialog (no frame). */
export const Corretiva: Story = {
  ...screen(COMPLETED),
  play: async ({ canvasElement }) => {
    // Stock-Count 20: the correction of a validated count sits in the menu of the header
    await userEvent.click(await within(canvasElement).findByRole('button', { name: 'Ações da contagem CT-0031' }))
    await userEvent.click(await within(document.body).findByRole('menuitem', { name: 'Contagem corretiva' }))
    await expect(await within(document.body).findByRole('dialog', { name: 'Abrir uma contagem corretiva?' })).toBeInTheDocument()
  },
}
/** Stock-Count 20 · F11: a reversed count, with the notice and the trail. */
export const Estornada = screen(REVERSED)
/** Stock-Count 20 · F08: "Estornar contagem" in the menu of the header. */
export const Estornar: Story = {
  ...screen(COMPLETED),
  play: async ({ canvasElement }) => {
    await userEvent.click(await within(canvasElement).findByRole('button', { name: 'Ações da contagem CT-0031' }))
    await userEvent.click(await within(document.body).findByRole('menuitem', { name: 'Estornar contagem' }))
    await expect(await within(document.body).findByRole('dialog', { name: 'Estornar a contagem CT-0031?' })).toBeInTheDocument()
  },
}
/** Frame 25 · no result before the submission. */
export const Estados = screen({ ...COMPLETED, status: 'in_progress', submitted_at: null, validated_at: null })
/** Stock-Count 13 · phone: cards with the menu of the item and the history folded. */
export const Celular = onViewport(ConcluidaAdmin, 'phone')
/** Stock-Count 13 · phone, stockist: cards without values. */
export const EstoquistaCelular = onViewport(Estoquista, 'phone')
