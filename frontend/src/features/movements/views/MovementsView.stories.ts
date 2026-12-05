import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'

import { DEFAULT_PERIOD, movementsKeys, POSTING_ROUTE_NAME } from '../constants'
import { COUNT_CONSUMPTION, movement, OUTGOING, page, PRODUCTION_OUTPUT, SALE_CONSUMPTION, SUMMARY } from '../fixtures'
import { periodRange } from '../utils'
import MovementsView from './MovementsView.vue'

// Sample lines (fictitious): a production output, a purchase reversed, its reversal, an outgoing, a waste, an adjustment
const MOVEMENTS = [
  // A line of a production order (Transactions 12): its order code links to it
  PRODUCTION_OUTPUT,
  movement({
    id: '0b1c2d3e-4f50-4a61-8b72-9c83d4e5f601',
    code: 'MV-0B1C2D3E',
    movement_type: 'reversal',
    quantity: '-15.000',
    total_value: '-1500.00',
    balance_after: '35.500',
    reason: 'Preço digitado errado: era R$ 89,90 o kg.',
    notes: null,
    reversal_of: { id: '3f2a9c1b-0d4e-4a5f-8b6c-7d8e9f0a1b2c', code: 'MV-3F2A9C1B' },
    is_reversible: false,
  }),
  movement({
    id: '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d',
    code: 'MV-1A2B3C4D',
    movement_type: 'stock_adjustment',
    item: { id: '9d8c7b6a-5f4e-4d3c-8b2a-1f0e9d8c7b6a', name: 'Arroz agulhinha', sku: null, category_name: 'Secos', unit: 'kg', kind: 'raw' },
    quantity: '2.000',
    unit_cost: '5.4000',
    total_value: '10.80',
    balance_after: '27.000',
    actor_name: 'Juliana Prado',
    reason: 'Sobra encontrada na contagem',
    notes: null,
  }),
  movement({
    id: '2b3c4d5e-6f70-4b81-9ca2-b3c4d5e6f708',
    code: 'MV-2B3C4D5E',
    movement_type: 'waste',
    quantity: '-2.450',
    unit_cost: '89.9000',
    total_value: '-220.26',
    balance_after: '43.050',
    reason: 'Validade vencida',
    notes: null,
  }),
  OUTGOING,
  movement({ reversed_by: { id: '0b1c2d3e-4f50-4a61-8b72-9c83d4e5f601', code: 'MV-0B1C2D3E' }, is_reversible: false }),
]

/** A query client already holding today's data: the story never calls the API. */
function filledClient(movements = MOVEMENTS): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  const period = periodRange(DEFAULT_PERIOD, new Date())
  client.setQueryData(
    movementsKeys.list({ search: '', type: null, itemKind: null, origin: null, categoryId: null, period, includeReversals: false, page: 1 }),
    page(movements, { total_items: 124, total_pages: 7 }),
  )
  client.setQueryData(movementsKeys.summary(period), SUMMARY)
  client.setQueryData(movementsKeys.categoryOptions, [
    { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d73', name: 'Carnes' },
    { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d71', name: 'Secos' },
  ])
  return client
}

function withSession(role: Role): void {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Rafael Souza', email: 'rafael.souza@seurestaurante.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role },
  })
}

/** The filters write the URL: the route must exist in the Storybook router. */
function useMovementsRoute(): void {
  const router = useRouter()
  if (!router.hasRoute('movimentacoes')) {
    router.addRoute({ path: '/movimentacoes', name: 'movimentacoes', component: { render: () => null } })
    // The order code of a production line links to it (Transactions 12)
    if (!router.hasRoute('producao-ordem')) router.addRoute({ path: '/producao/:orderId', name: 'producao-ordem', component: { render: () => null } })
    // The posting code of a sale line links to it, for the admin (Transactions 17)
    if (!router.hasRoute(POSTING_ROUTE_NAME)) router.addRoute({ path: '/vendas/:postingId', name: POSTING_ROUTE_NAME, component: { render: () => null } })
  }
}

const meta = {
  title: 'Movements/MovementsView',
  component: MovementsView,
  parameters: {
    layout: 'padded',
    // Menus, the panel and the calendar are teleported to <body>
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
} satisfies Meta<typeof MovementsView>

export default meta
type Story = StoryObj<typeof meta>

function screen(role: Role, movements = MOVEMENTS): Story {
  return {
    decorators: [
      () => {
        withSession(role)
        return {
          components: { BaseTooltipProvider },
          setup: useMovementsRoute,
          provide: { [VUE_QUERY_CLIENT]: filledClient(movements) },
          template:
            '<BaseTooltipProvider><div class="mx-auto max-w-[1280px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

export const Admin = screen('admin')
export const Stockist = screen('stockist')
/** A manual line, a production line and a sale line together (Transactions 17), for the axe. */
export const ComVenda = screen('admin', [movement(), PRODUCTION_OUTPUT, SALE_CONSUMPTION])
/** The lines of the count and of production (J03): "Consumo da contagem", "Entrada de produção". */
export const ComContagem = screen('admin', [movement(), COUNT_CONSUMPTION, PRODUCTION_OUTPUT])

// --- "Período do painel" (Transactions 21): a dashboard shortcut to the purchases of an interval ---
const PANEL_PERIOD = { createdFrom: '2026-11-23T07:00:00.000Z', createdTo: '2026-11-30T07:00:00.000Z' }

function panelClient(): QueryClient {
  const client = filledClient()
  client.setQueryData(
    movementsKeys.list({ search: '', type: 'purchase', itemKind: null, origin: null, categoryId: null, period: PANEL_PERIOD, includeReversals: true, page: 1 }),
    page([movement(), movement({ id: '4f2a9c1b-0d4e-4a5f-8b6c-7d8e9f0a1b2c', code: 'MV-4F2A9C1B', movement_type: 'reversal', quantity: '-15.000', total_value: '-1500.00', reversal_of: { id: '3f2a9c1b-0d4e-4a5f-8b6c-7d8e9f0a1b2c', code: 'MV-3F2A9C1B' }, is_reversible: false })]),
  )
  client.setQueryData(movementsKeys.summary(PANEL_PERIOD), SUMMARY)
  return client
}

/** The purchases and their reversals in the exact instants of the dashboard, with the chip. */
export const PeriodoDoPainel: Story = {
  decorators: [
    () => {
      withSession('admin')
      return {
        components: { BaseTooltipProvider },
        setup() {
          useMovementsRoute()
          void useRouter().replace({
            name: 'movimentacoes',
            query: { tipo: 'entrada', periodo: 'painel', de: PANEL_PERIOD.createdFrom, ate: PANEL_PERIOD.createdTo },
          })
        },
        provide: { [VUE_QUERY_CLIENT]: panelClient() },
        template:
          '<BaseTooltipProvider><div class="mx-auto max-w-[1280px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
      }
    },
  ],
}
