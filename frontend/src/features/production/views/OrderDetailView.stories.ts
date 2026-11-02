import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'

import { productionKeys } from '../constants'
import {
  COMPLETED_DETAIL,
  COMPLETED_FOR_COOK,
  LOST_DETAIL,
  orderDetail,
  orderItem,
  PENDING,
  PRODUCTION_TEST_ROUTES,
  UNUSED_DETAIL,
} from '../fixtures'
import type { Order } from '../types'
import OrderDetailView from './OrderDetailView.vue'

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

/** The recipe, the movements and the overview are linked from the page. */
function useRoutes(): void {
  const router = useRouter()
  for (const [path, name] of [
    ...PRODUCTION_TEST_ROUTES,
    ['/fichas-tecnicas/:recipeId', 'ficha-tecnica'],
    ['/movimentacoes', 'movimentacoes'],
  ] as const) {
    if (!router.hasRoute(name)) router.addRoute({ path, name, component: { render: () => null } })
  }
}

const meta = {
  title: 'Production/OrderDetailView',
  component: OrderDetailView,
  args: { orderId: PENDING.id },
  parameters: {
    layout: 'padded',
    // Dialogs and tooltips are teleported to <body>
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
} satisfies Meta<typeof OrderDetailView>

export default meta
type Story = StoryObj<typeof meta>

/** The page with the order already in the cache: the story never calls the API. */
function screen(order: Order, role: Role = 'admin'): Story {
  return {
    decorators: [
      () => {
        withSession(role)
        const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
        client.setQueryData(productionKeys.order(PENDING.id), order)
        return {
          components: { BaseTooltipProvider },
          setup: useRoutes,
          provide: { [VUE_QUERY_CLIENT]: client },
          template: '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

export const Pending = screen(orderDetail())
export const PendingShort = screen(
  orderDetail({ items: [orderItem('tomate', { balance_quantity: '40.000', status: 'partial' }), orderItem('alho')] }),
)
export const CompletedAdmin = screen(COMPLETED_DETAIL)
export const CompletedCook = screen(COMPLETED_FOR_COOK, 'cook')
export const CancelledUnused = screen(UNUSED_DETAIL)
export const CancelledWithLoss = screen(LOST_DETAIL)
