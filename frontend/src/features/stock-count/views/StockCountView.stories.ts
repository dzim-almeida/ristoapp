import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'

import { OVERVIEW_ROUTE_NAME, stockCountKeys } from '../constants'
import { EXECUTIONS, OVERVIEW, RESPONSIBLES, oldRoutineExecution, page } from '../test-support/fixtures'
import { EXECUTIONS_DEFAULTS } from '../schemas/filters.schema'
import { LATER_ROUTES, onViewport, STORY_VIEWPORTS } from '../test-support/test-utils'
import type { ExecutionListEntry } from '../types'
import StockCountView from './StockCountView.vue'

/** A query client already holding the data of the page: the story never calls the API. */
function filledClient(executions: ExecutionListEntry[]): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  client.setQueryData(stockCountKeys.overview, OVERVIEW)
  // The key of the view: the filters without the period, turned into days
  const { period: _period, ...executionFilters } = EXECUTIONS_DEFAULTS
  const executionsQuery = { ...executionFilters, dateFrom: null, dateTo: null }
  client.setQueryData(stockCountKeys.executions(executionsQuery), page(executions, { total_items: executions.length ? 24 : 0, total_pages: 2 }))
  client.setQueryData(stockCountKeys.responsibles, RESPONSIBLES)
  return client
}

/** Every query fails (no API in the Storybook): the error state of frame 9. */
function failingClient(): QueryClient {
  return new QueryClient({
    defaultOptions: { queries: { retry: false, staleTime: Infinity } },
  })
}

function withRole(role: Role): void {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Carlos André', email: 'carlos.andre@seurestaurante.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role, is_owner: false },
  })
}

/** The filters write the URL, and the buttons and links show once their routes exist. */
function useStockCountRoutes() {
  return () => {
    const router = useRouter()
    if (!router.hasRoute(OVERVIEW_ROUTE_NAME)) router.addRoute({ path: '/contagem', name: OVERVIEW_ROUTE_NAME, component: { render: () => null } })
    for (const route of LATER_ROUTES) if (!router.hasRoute(route.name!)) router.addRoute(route)
    void router.replace({ name: OVERVIEW_ROUTE_NAME, query: {} })
  }
}

const meta = {
  title: 'StockCount/StockCountView',
  component: StockCountView,
  parameters: {
    layout: 'padded',
    viewport: { options: STORY_VIEWPORTS },
    // The selects and the menus are teleported to <body>
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
} satisfies Meta<typeof StockCountView>

export default meta
type Story = StoryObj<typeof meta>

function screen(options: { role?: Role; client: () => QueryClient }): Story {
  return {
    decorators: [
      () => {
        withRole(options.role ?? 'admin')
        return {
          components: { BaseTooltipProvider },
          setup: useStockCountRoutes(),
          provide: { [VUE_QUERY_CLIENT]: options.client() },
          template:
            '<BaseTooltipProvider><div class="mx-auto max-w-[1280px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

/** Frame 2 · Visão Geral — Contagens (admin), named counts and one old count by its code. */
export const Contagens = screen({ client: () => filledClient([...EXECUTIONS, oldRoutineExecution()]) })
/** Frame 9 · no count yet. */
export const Vazio = screen({ client: () => filledClient([]) })
/** Frame 9 · the list failed (no API in the Storybook). */
export const Erro = screen({ client: failingClient })
/** Frame 13 · the stockist: only "Nova contagem", no responsible filter, no row menu. */
export const Estoquista = screen({ role: 'stockist', client: () => filledClient(EXECUTIONS) })
/** Stock-Count 13 · phone: cards, the "+" menu and the "Filtros" panel. */
export const Celular = onViewport(Contagens, 'phone')
/** Stock-Count 13 · tablet: the narrow table. */
export const Tablet = onViewport(Contagens, 'tablet')
