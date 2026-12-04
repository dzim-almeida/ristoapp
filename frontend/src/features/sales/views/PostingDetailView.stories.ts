import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { expect, userEvent, within } from 'storybook/test'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { POSTING_ROUTE_NAME, salesKeys, SALES_ROUTE_NAME, SHORTFALLS_ROUTE_NAME, STOCK_ITEM_ROUTE_NAME } from '../constants'
import { postingDetail } from '../fixtures'
import type { PostingDetail } from '../types'
import PostingDetailView from './PostingDetailView.vue'

function setup(posting: PostingDetail) {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Carlos André', email: 'carlos.andre@seurestaurante.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role: 'admin' },
  })
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  client.setQueryData(salesKeys.posting(posting.id), posting)
  return client
}

/** The page reads the id from the route: the story opens the posting's address. */
function useRoutes(): void {
  const router = useRouter()
  const stub = { render: () => null }
  if (!router.hasRoute(SALES_ROUTE_NAME)) router.addRoute({ path: '/vendas', name: SALES_ROUTE_NAME, component: stub })
  if (!router.hasRoute(SHORTFALLS_ROUTE_NAME)) router.addRoute({ path: '/vendas/divergencias', name: SHORTFALLS_ROUTE_NAME, component: stub })
  if (!router.hasRoute(STOCK_ITEM_ROUTE_NAME)) router.addRoute({ path: '/estoque/insumos/:itemId', name: STOCK_ITEM_ROUTE_NAME, component: stub })
  if (!router.hasRoute(POSTING_ROUTE_NAME)) router.addRoute({ path: '/vendas/:postingId', name: POSTING_ROUTE_NAME, component: stub })
  void router.replace({ name: POSTING_ROUTE_NAME, params: { postingId: postingDetail().id } })
}

const meta = {
  title: 'Sales/PostingDetailView',
  component: PostingDetailView,
  parameters: { layout: 'padded', a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } } },
} satisfies Meta<typeof PostingDetailView>

export default meta
type Story = StoryObj<typeof meta>

function screen(posting: () => PostingDetail): Story {
  return {
    decorators: [
      () => ({
        components: { BaseTooltipProvider },
        setup: useRoutes,
        provide: { [VUE_QUERY_CLIENT]: setup(posting()) },
        template: '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
      }),
    ],
  }
}

/** The frame K03 (Sales 21). */
export const Confirmado = screen(() => postingDetail())
/** Cancelled: the notice, no action. */
export const Cancelado = screen(() =>
  postingDetail({
    status: 'reversed',
    reversal: { reversed_at: '2026-11-16T10:02:00-03:00', reversed_by_name: 'Marcos Silva', reason: 'Arquivo do dia errado' },
  }),
)

/** The cancellation dialog of the frame K04. */
export const CancelarDialogo: Story = {
  ...Confirmado,
  // Waits for the header (the page renders after the route is set), then checks the dialog opened
  play: async ({ canvasElement }) => {
    await userEvent.click(await within(canvasElement).findByRole('button', { name: 'Cancelar lançamento' }))
    await expect(await within(document.body).findByRole('dialog', { name: 'Cancelar o lançamento VD-2026-007?' })).toBeVisible()
  },
}
