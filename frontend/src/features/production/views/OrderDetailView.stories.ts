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

// --- Production 10: the shelf life, the separation and the lot ---------------------------------

const REFRIGERADO = {
  conservation_mode_id: '0b8f2c1e-4d5a-4b6c-8d7e-9f0a1b2c3d41',
  name: 'Refrigerado',
  temperature_range: 'até 4 °C',
  shelf_life: { value: 3, unit: 'days' as const, hours: 72 },
}
const CONGELADO = {
  conservation_mode_id: '0b8f2c1e-4d5a-4b6c-8d7e-9f0a1b2c3d42',
  name: 'Congelado',
  temperature_range: '−18 °C ou menos',
  shelf_life: { value: 30, unit: 'days' as const, hours: 720 },
}
const inHours = (hours: number) => new Date(Date.now() + hours * 3_600_000).toISOString()
const FUNDO_LOT = { id: '7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e87', code: 'OP-2026-087', item_name: 'Fundo de Legumes', expires_at: inHours(9) }
const CALDO_LOT = { id: '7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e89', code: 'OP-2026-089', item_name: 'Caldo de Frango', expires_at: inHours(30) }
const semiItem = (id: string, name: string, required: string) => ({ id, name, unit: 'l' as const, kind: 'semi_prepared' as const, is_active: true, required })

const FUNDO = semiItem('1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c02', 'Fundo de Legumes', '2.000')
const CALDO = semiItem('1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c04', 'Caldo de Frango', '1.000')

export const PendingSeparation = screen(
  orderDetail({
    planned_quantity: '10.000',
    shelf_lives: [REFRIGERADO, CONGELADO],
    separation_status: 'missing',
    items: [
      orderItem('tomate', {
        item: { id: FUNDO.id, name: FUNDO.name, unit: 'l', kind: 'semi_prepared', is_active: true },
        required_quantity: FUNDO.required,
        separated_quantity: '2.000',
        missing_quantity: '0.000',
        planned_lots: [{ lot: FUNDO_LOT, quantity: '2.000', portions_label: 'Porção 1 de 6' }],
      }),
      orderItem('tomate', {
        item: { id: CALDO.id, name: CALDO.name, unit: 'l', kind: 'semi_prepared', is_active: true },
        required_quantity: CALDO.required,
        separated_quantity: '0.000',
        missing_quantity: '1.000',
        suggested_lot: CALDO_LOT,
      }),
      orderItem('tomate'),
      orderItem('alho'),
    ],
  }),
)

export const CompletedWithLot = screen(
  orderDetail({
    ...COMPLETED_DETAIL,
    shelf_lives: [REFRIGERADO],
    lot: {
      id: '7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e5f',
      code: 'OP-2026-084',
      expires_at: FUNDO_LOT.expires_at,
      status: 'valid',
      conservation_mode: { name: 'Refrigerado', temperature_range: 'até 4 °C', shelf_life: { value: 3, unit: 'days', hours: 72 } },
      label_count: 5,
      balance: '10.500',
      limited_by: FUNDO_LOT,
      origin_unlotted: false,
    },
  }),
)
