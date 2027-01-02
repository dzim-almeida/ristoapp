import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'

import { lotKeys, productionKeys } from '../constants'
import { LOT, LOT_ID, LOT_LABELS, LOT_MOVEMENTS, LOT_ORDER, PRODUCTION_TEST_ROUTES } from '../fixtures'
import type { Lot } from '../types'
import LotDetailView from './LotDetailView.vue'

function filledClient(lot: Lot): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  client.setQueryData(lotKeys.lot(LOT_ID), lot)
  client.setQueryData(lotKeys.labels(LOT_ID), LOT_LABELS)
  client.setQueryData(productionKeys.order(lot.reference_id), LOT_ORDER)
  client.setQueryData(lotKeys.movements(LOT_ID, 1), LOT_MOVEMENTS)
  return client
}

function withSession(role: Role): void {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Ana Souza', email: 'ana.souza@seurestaurante.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Restaurante Bella Massa', role, is_owner: false },
  })
}

function useProductionRoutes(): void {
  const router = useRouter()
  for (const [path, name] of PRODUCTION_TEST_ROUTES) {
    if (!router.hasRoute(name)) router.addRoute({ path, name, component: { render: () => null } })
  }
}

const meta = {
  title: 'Production/LotDetailView',
  component: LotDetailView,
  args: { lotId: LOT_ID },
  parameters: { layout: 'padded', a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } } },
} satisfies Meta<typeof LotDetailView>

export default meta
type Story = StoryObj<typeof meta>

function screen(role: Role, lot: Lot = LOT): Story {
  return {
    decorators: [
      () => {
        withSession(role)
        return {
          components: { BaseTooltipProvider },
          setup: useProductionRoutes,
          provide: { [VUE_QUERY_CLIENT]: filledClient(lot) },
          template: '<BaseTooltipProvider><div class="mx-auto max-w-[1280px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

export const Admin = screen('admin', { ...LOT, expires_at: new Date(Date.now() + 50 * 3_600_000).toISOString() })
export const Cook = screen('cook')
export const Expired = screen('admin', { ...LOT, status: 'expired', expires_at: new Date(Date.now() - 2 * 3_600_000).toISOString() })
