import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { expect, userEvent, within } from 'storybook/test'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { salesKeys, SALES_ROUTE_NAME, STOCK_ITEM_ROUTE_NAME } from '../constants'
import { shortfalls, SHORTFALLS_SUMMARY } from '../fixtures'
import type { Shortfall, ShortfallsSummary } from '../types'
import ShortfallsView from './ShortfallsView.vue'

function setup(rows: Shortfall[], summary: ShortfallsSummary) {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Carlos André', email: 'carlos.andre@seurestaurante.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role: 'admin' },
  })
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  client.setQueryData(salesKeys.shortfalls({ search: '', reason: null, page: 1 }), {
    data: rows,
    meta: { page: 1, page_size: 20, total_items: rows.length, total_pages: 1 },
  })
  client.setQueryData(salesKeys.shortfallsSummary, summary)
  return client
}

function useRoutes(): void {
  const router = useRouter()
  const stub = { render: () => null }
  if (!router.hasRoute(SALES_ROUTE_NAME)) router.addRoute({ path: '/vendas', name: SALES_ROUTE_NAME, component: stub })
  if (!router.hasRoute(STOCK_ITEM_ROUTE_NAME)) router.addRoute({ path: '/estoque/insumos/:itemId', name: STOCK_ITEM_ROUTE_NAME, component: stub })
}

const meta = {
  title: 'Sales/ShortfallsView',
  component: ShortfallsView,
  parameters: { layout: 'padded', a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } } },
} satisfies Meta<typeof ShortfallsView>

export default meta
type Story = StoryObj<typeof meta>

function screen(rows: () => Shortfall[], summary: ShortfallsSummary = SHORTFALLS_SUMMARY): Story {
  return {
    decorators: [
      () => ({
        components: { BaseTooltipProvider },
        setup: useRoutes,
        provide: { [VUE_QUERY_CLIENT]: setup(rows(), summary) },
        template: '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
      }),
    ],
  }
}

/** The frame 659:2. */
export const ComDivergencias = screen(() => shortfalls())
/** Nothing pending. */
export const Vazio = screen(() => [], {
  items: 0,
  postings: 0,
  posting_codes: [],
  oldest_posting_code: null,
  oldest_confirmed_at: null,
  resolvable_items: 0,
})
/** The dialog of the frame 659:296. */
export const ResolverDialogo: Story = {
  ...ComDivergencias,
  // Waits for the rows (the page renders after the route is set), then checks the dialog opened
  play: async ({ canvasElement }) => {
    const [resolve] = await within(canvasElement).findAllByRole('button', { name: /^Resolver / })
    await userEvent.click(resolve!)
    await expect(await within(document.body).findByRole('dialog', { name: 'Resolver divergência' })).toBeVisible()
  },
}
