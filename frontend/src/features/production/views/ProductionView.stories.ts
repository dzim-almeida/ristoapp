import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'

import { lotKeys, productionKeys } from '../constants'
import { LOTS_SUMMARY, ORDERS, page, PRODUCTION_TEST_ROUTES, SUMMARY } from '../fixtures'
import { dayPeriod } from '../utils'
import ProductionView from './ProductionView.vue'

const MOLHO_CATEGORY_ID = '3f9a1c2e-5b7d-4e8f-9a0b-1c2d3e4f5a6b'

/** A query client already holding the data: the story never calls the API. */
function filledClient(): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  client.setQueryData(productionKeys.list({ search: '', status: null, categoryId: null, period: null, page: 1 }), page(ORDERS, 18))
  client.setQueryData(productionKeys.categoryOptions, [{ id: MOLHO_CATEGORY_ID, name: 'Bases, Molhos & Caldos' }])
  client.setQueryData(productionKeys.summary(dayPeriod(new Date())), SUMMARY)
  client.setQueryData(lotKeys.summary, LOTS_SUMMARY)
  return client
}

function withSession(role: Role): void {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Rafael Souza', email: 'rafael.souza@seurestaurante.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role, is_owner: false },
  })
}

/** The codes, the menu and the header button link to the other production pages. */
function useProductionRoutes(): void {
  const router = useRouter()
  for (const [path, name] of PRODUCTION_TEST_ROUTES) {
    if (!router.hasRoute(name)) router.addRoute({ path, name, component: { render: () => null } })
  }
}

const meta = {
  title: 'Production/ProductionView',
  component: ProductionView,
  parameters: {
    layout: 'padded',
    // Menus and tooltips are teleported to <body>
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
} satisfies Meta<typeof ProductionView>

export default meta
type Story = StoryObj<typeof meta>

function screen(role: Role): Story {
  return {
    decorators: [
      () => {
        withSession(role)
        return {
          components: { BaseTooltipProvider },
          setup: useProductionRoutes,
          provide: { [VUE_QUERY_CLIENT]: filledClient() },
          template:
            '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

export const Admin = screen('admin')
export const Cook = screen('cook')
