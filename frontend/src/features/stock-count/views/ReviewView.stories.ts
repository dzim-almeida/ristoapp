import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { expect, userEvent, within } from 'storybook/test'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { OVERVIEW_ROUTE_NAME, REVIEW_ROUTE_NAME, stockCountKeys } from '../constants'
import { executionInProgress, executionItem, page, PENDINGS, RESPONSIBLES, RESULT_ITEMS, RESULT_SUMMARY, SALES_STATUS, SEMI_ITEM } from '../fixtures'
import { LATER_ROUTES, onViewport, STORY_VIEWPORTS } from '../test-utils'
import type { Pendings, ResultSummary } from '../types'
import ReviewView from './ReviewView.vue'

const now = new Date()
const SENT = executionInProgress({
  status: 'awaiting_validation',
  started_at: new Date(now.getTime() - 2 * 3600 * 1000).toISOString(),
  submitted_at: new Date(now.getTime() - 20 * 60 * 1000).toISOString(),
  progress: { total: 15, counted: 14, pending: 0, excluded: 1 },
})
const EXCLUDED = executionItem({
  id: '9e0f1a2b-3c4d-4e5f-8a6b-7c8d9e0f1a2b',
  status: 'excluded',
  item: { ...executionItem().item, name: 'Água com Gás 500 ml' },
  excluded: { reason: 'Garrafa quebrada, item descontinuado.', by: 'Carlos André', at: now.toISOString() },
})

/** No pending and no warning: the validation is open. */
const CLEAR: Pendings = { ...PENDINGS, required: [], warnings: [] }

function filledClient(summary: ResultSummary, pendings: Pendings): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  client.setQueryData(stockCountKeys.execution(SENT.id), SENT)
  client.setQueryData(stockCountKeys.result(SENT.id, { search: '', groupId: null, divergence: 'all', page: 1 }), page(RESULT_ITEMS, { total_items: 14 }))
  client.setQueryData(stockCountKeys.resultSummary(SENT.id), summary)
  client.setQueryData(stockCountKeys.excluded(SENT.id), [EXCLUDED])
  client.setQueryData(stockCountKeys.resultItems(SENT.id, 'all'), RESULT_ITEMS)
  client.setQueryData(stockCountKeys.pendings(SENT.id), pendings)
  client.setQueryData(stockCountKeys.allItems(SENT.id), [executionItem(), SEMI_ITEM])
  client.setQueryData(stockCountKeys.salesStatus, { ...SALES_STATUS, posted_until: new Date(now.getTime() - 3 * 86400 * 1000).toISOString().slice(0, 10) })
  client.setQueryData(stockCountKeys.responsibles, RESPONSIBLES)
  return client
}

function signIn(): void {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Carlos André', email: 'carlos.andre@seurestaurante.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role: 'admin' },
  })
}

const meta = {
  title: 'StockCount/ReviewView',
  component: ReviewView,
  parameters: { layout: 'padded', viewport: { options: STORY_VIEWPORTS }, a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } } },
} satisfies Meta<typeof ReviewView>

export default meta
type Story = StoryObj<typeof meta>

function screen(summary: ResultSummary = RESULT_SUMMARY, pendings: Pendings = PENDINGS): Story {
  return {
    decorators: [
      () => {
        signIn()
        return {
          components: { BaseTooltipProvider },
          setup() {
            const router = useRouter()
            if (!router.hasRoute(OVERVIEW_ROUTE_NAME)) router.addRoute({ path: '/contagem', name: OVERVIEW_ROUTE_NAME, component: { render: () => null } })
            for (const route of LATER_ROUTES) if (!router.hasRoute(route.name!)) router.addRoute(route)
            void router.replace({ name: REVIEW_ROUTE_NAME, params: { executionId: SENT.id } })
          },
          provide: { [VUE_QUERY_CLIENT]: filledClient(summary, pendings) },
          template: '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

/** F01b · Conferência: three pendings, five warnings, the cards and the foot of the table (Stock-Count 19). */
export const Conferencia = screen()
/** F14 · the drawer of the pendings. */
export const Pendencias: Story = {
  ...screen(),
  play: async ({ canvasElement }) => {
    const [pendings] = await within(canvasElement).findAllByRole('button', { name: 'Ver detalhes' })
    await userEvent.click(pendings!)
    await expect(await within(document.body).findByRole('dialog', { name: 'Pendências para resolver' })).toBeInTheDocument()
  },
}
/** F16 · the drawer of the warnings. */
export const Avisos: Story = {
  ...screen(),
  play: async ({ canvasElement }) => {
    const buttons = await within(canvasElement).findAllByRole('button', { name: 'Ver detalhes' })
    await userEvent.click(buttons.at(-1)!)
    await expect(await within(document.body).findByRole('dialog', { name: 'Avisos da contagem' })).toBeInTheDocument()
  },
}
/** F05 · "Validar e baixar", with no pending left. */
export const Dialogos: Story = {
  ...screen(RESULT_SUMMARY, CLEAR),
  play: async ({ canvasElement }) => {
    await userEvent.click(await within(canvasElement).findByRole('button', { name: 'Validar e baixar' }))
    await expect(await within(document.body).findByRole('dialog', { name: 'Validar e baixar o estoque?' })).toBeInTheDocument()
  },
}
/** Frame 25 · every item excluded. */
export const TudoExcluido = screen({ ...RESULT_SUMMARY, items_counted: 0, items_excluded: 15 }, CLEAR)
/** Stock-Count 13 · phone: one card per item, the filters in a panel. */
export const Celular = onViewport(Conferencia, 'phone')
/** Stock-Count 13 · tablet: the name of the item opens its drawer. */
export const Tablet = onViewport(Conferencia, 'tablet')
