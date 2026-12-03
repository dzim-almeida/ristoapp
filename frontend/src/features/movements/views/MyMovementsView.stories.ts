import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { LOTS_ROUTE_NAME, movementsKeys } from '../constants'
import { myMovement } from '../fixtures'
import type { MyMovement } from '../types'
import MyMovementsView from './MyMovementsView.vue'

const hoursAgo = (hours: number) => new Date(Date.now() - hours * 3_600_000).toISOString()

// Sample lines (fictitious), one of each kind, over today and yesterday
const ROWS: MyMovement[] = [
  myMovement({ occurred_at: hoursAgo(1) }),
  myMovement({ id: '7a1b2c3d-4e5f-4a6b-8c7d-0000000000a2', kind: 'label_return', use_id: null, occurred_at: hoursAgo(2) }),
  myMovement({
    id: '7a1b2c3d-4e5f-4a6b-8c7d-0000000000a4',
    kind: 'production',
    lot_code: null,
    label: null,
    use_id: null,
    reference_code: 'OP-2026-091',
    quantity: '5.000',
    occurred_at: hoursAgo(3),
  }),
  myMovement({
    id: '7a1b2c3d-4e5f-4a6b-8c7d-0000000000a5',
    kind: 'declared_loss',
    item: { id: '7a1b2c3d-4e5f-4a6b-8c7d-0000000000c1', name: 'Leite integral', unit: 'l' },
    quantity: '2.000',
    lot_code: null,
    label: null,
    use_id: null,
    loss_id: '7a1b2c3d-4e5f-4a6b-8c7d-0000000000b1',
    cause: 'spoiled',
    can_edit: true,
    occurred_at: hoursAgo(26),
  }),
  myMovement({ id: '7a1b2c3d-4e5f-4a6b-8c7d-0000000000a3', kind: 'label_leftover', use_id: null, occurred_at: hoursAgo(27) }),
  myMovement({ id: '7a1b2c3d-4e5f-4a6b-8c7d-0000000000a6', kind: 'discard', label: null, use_id: null, quantity: '2.500', occurred_at: hoursAgo(28) }),
]

/** A query client already holding the page: the story never calls the API. */
function filledClient(rows: MyMovement[]): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  client.setQueryData(movementsKeys.mine(1), {
    data: rows,
    meta: { page: 1, page_size: 50, total_items: rows.length, total_pages: rows.length ? 1 : 0 },
  })
  return client
}

function useRoutes(): void {
  const router = useRouter()
  for (const [path, name] of [
    ['/minhas-movimentacoes', 'minhas-movimentacoes'],
    ['/producao/lotes', LOTS_ROUTE_NAME],
  ] as const) {
    if (!router.hasRoute(name)) router.addRoute({ path, name, component: { render: () => null } })
  }
}

const meta = {
  title: 'Movements/MyMovementsView',
  component: MyMovementsView,
  parameters: {
    layout: 'padded',
    // Menus and dialogs are teleported to <body>
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
} satisfies Meta<typeof MyMovementsView>

export default meta
type Story = StoryObj<typeof meta>

function screen(rows: MyMovement[]): Story {
  return {
    decorators: [
      () => {
        const pinia = createPinia()
        setActivePinia(pinia)
        useAuthStore(pinia).setSession({
          access_token: 'story',
          token_type: 'bearer',
          user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Ana Souza', email: 'ana.souza@seurestaurante.com' },
          company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role: 'cook' },
        })
        return {
          components: { BaseTooltipProvider },
          setup: useRoutes,
          provide: { [VUE_QUERY_CLIENT]: filledClient(rows) },
          template: '<BaseTooltipProvider><div class="mx-auto max-w-[1280px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

/** The six kinds (B11): today and yesterday. Without the label host, no "Ler etiqueta" nor "Devolver". */
export const Cozinheiro = screen(ROWS)
/** Nothing in the last 7 days (B10). */
export const Vazio = screen([])
