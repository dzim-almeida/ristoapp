import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { NEW_POSTING_ROUTE_NAME, POSTING_ROUTE_NAME, salesKeys, SALES_ROUTE_NAME } from '../constants'
import { MISSING_DAYS, NEVER_POSTED_STATUS, OVERDUE_STATUS, POSTINGS, postingsPage, salesStatus, SUMMARY } from '../fixtures'
import type { MissingDays, PostingListEntry, PostingsSummary, SalesStatus } from '../types'
import SalesView from './SalesView.vue'

const EMPTY_SUMMARY: PostingsSummary = {
  consumption_value: '0.00',
  postings: 0,
  total_revenue: null,
  covered_percent: null,
  postings_without_value: 0,
  postings_value_pending: 0,
}

/** A query client already holding the data of the page: the story never calls the API. */
function filledClient(
  postings: PostingListEntry[],
  summary: PostingsSummary,
  status: SalesStatus,
  missing: MissingDays = { since: null, ranges: [], total_days: 0 },
): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  const total = postings.length ? 24 : 0
  client.setQueryData(
    salesKeys.list({ search: '', status: null, source: null, salesFrom: null, salesTo: null, page: 1 }),
    postingsPage(postings, { total_items: total, total_pages: postings.length ? 2 : 0 }),
  )
  client.setQueryData(salesKeys.summary({ from: null, to: null }), summary)
  client.setQueryData(salesKeys.missingDays, missing)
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
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role: 'admin', is_owner: false },
  })
}

/** The filters write the URL, and the lines link to the upload and the posting: the routes must exist. */
function useSalesRoute(): void {
  const router = useRouter()
  const routes = [
    { path: '/vendas', name: SALES_ROUTE_NAME },
    { path: '/vendas/novo', name: NEW_POSTING_ROUTE_NAME },
    { path: '/vendas/:postingId', name: POSTING_ROUTE_NAME },
  ]
  for (const route of routes) if (!router.hasRoute(route.name)) router.addRoute({ ...route, component: { render: () => null } })
}

const meta = {
  title: 'Sales/SalesView',
  component: SalesView,
  parameters: {
    layout: 'fullscreen', // the paddings of the MainLayout come from the wrapper
    // The selects and the dialog are teleported to <body>
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
} satisfies Meta<typeof SalesView>

export default meta
type Story = StoryObj<typeof meta>

function screen(postings: PostingListEntry[], summary: PostingsSummary, status: SalesStatus, missing?: MissingDays): Story {
  return {
    decorators: [
      () => {
        withAdmin()
        return {
          components: { BaseTooltipProvider },
          setup: useSalesRoute,
          provide: { [VUE_QUERY_CLIENT]: filledClient(postings, summary, status, missing) },
          template:
            '<BaseTooltipProvider><div class="mx-auto max-w-[1280px] bg-app-background p-4 sm:p-6 lg:p-8"><story /></div></BaseTooltipProvider>',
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
/** Days missing between the postings, with something to be confirmed in the cards (Sales 41). */
export const DiasFaltantes = screen(
  POSTINGS.map((posting, index) => (index === 0 ? { ...posting, value_pending: true } : posting)),
  { ...SUMMARY, postings_value_pending: 1, postings_without_value: 2 },
  OVERDUE_STATUS,
  MISSING_DAYS,
)
