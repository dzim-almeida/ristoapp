import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { salesKeys, SALES_ROUTE_NAME, SHORTFALLS_ROUTE_NAME } from '../constants'
import { NEVER_POSTED_STATUS, OVERDUE_STATUS, POSTINGS, postingsPage, salesStatus, SUMMARY } from '../fixtures'
import type { PostingListEntry, PostingsSummary, SalesStatus } from '../types'
import SalesView from './SalesView.vue'

const EMPTY_SUMMARY: PostingsSummary = {
  month_postings: 0,
  last_period_start: null,
  last_period_end: null,
  consumption_value: '0.00',
  last_revenue_percent: null,
  open_shortfall_items: 0,
  open_shortfall_postings: 0,
}

/** A query client already holding the data of the page: the story never calls the API. */
function filledClient(postings: PostingListEntry[], summary: PostingsSummary, status: SalesStatus): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  const total = postings.length ? 24 : 0
  client.setQueryData(
    salesKeys.list({ search: '', status: null, source: null, confirmedFrom: null, page: 1 }),
    postingsPage(postings, { total_items: total, total_pages: postings.length ? 2 : 0 }),
  )
  client.setQueryData(salesKeys.summary(null), summary)
  client.setQueryData(salesKeys.status, status)
  return client
}

function withAdmin(): void {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Carlos André', email: 'carlos.andre@seurestaurante.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role: 'admin' },
  })
}

/** The filters write the URL: the route must exist in the Storybook router. */
function useSalesRoute(): void {
  const router = useRouter()
  if (!router.hasRoute(SALES_ROUTE_NAME)) router.addRoute({ path: '/vendas', name: SALES_ROUTE_NAME, component: { render: () => null } })
  // The shortfalls notice and card link only when the route exists (user review 2026-11-23)
  if (!router.hasRoute(SHORTFALLS_ROUTE_NAME)) router.addRoute({ path: '/vendas/divergencias', name: SHORTFALLS_ROUTE_NAME, component: { render: () => null } })
}

const meta = {
  title: 'Sales/SalesView',
  component: SalesView,
  parameters: {
    layout: 'padded',
    // The selects and the dialog are teleported to <body>
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
} satisfies Meta<typeof SalesView>

export default meta
type Story = StoryObj<typeof meta>

function screen(postings: PostingListEntry[], summary: PostingsSummary, status: SalesStatus): Story {
  return {
    decorators: [
      () => {
        withAdmin()
        return {
          components: { BaseTooltipProvider },
          setup: useSalesRoute,
          provide: { [VUE_QUERY_CLIENT]: filledClient(postings, summary, status) },
          template:
            '<BaseTooltipProvider><div class="mx-auto max-w-[1280px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

/** Up to date: no reminder. */
export const Padrao = screen(POSTINGS, SUMMARY, salesStatus())
/** No posting yet: the empty history and the "nothing posted" reminder. */
export const Vazio = screen([], EMPTY_SUMMARY, NEVER_POSTED_STATUS)
/** Past the rhythm: the reminder of the frame 640:2. */
export const Atrasado = screen(POSTINGS, SUMMARY, OVERDUE_STATUS)
