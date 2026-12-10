import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'

import { OVERVIEW_ROUTE_NAME, stockCountKeys } from '../constants'
import { EXECUTIONS, GROUP_OPTIONS, OVERVIEW, RESPONSIBLES, ROUTINES, page } from '../test-support/fixtures'
import { EXECUTIONS_DEFAULTS, ROUTINES_DEFAULTS } from '../schemas/filters.schema'
import { LATER_ROUTES, onViewport, STORY_VIEWPORTS } from '../test-support/test-utils'
import type { ExecutionListEntry, RoutineListEntry } from '../types'
import StockCountView from './StockCountView.vue'

/** A query client already holding the data of the page: the story never calls the API. */
function filledClient(routines: RoutineListEntry[], executions: ExecutionListEntry[]): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  client.setQueryData(stockCountKeys.overview, OVERVIEW)
  client.setQueryData(stockCountKeys.routines(ROUTINES_DEFAULTS), page(routines))
  client.setQueryData(stockCountKeys.routinesTotal, page(routines.slice(0, 1), { total_items: routines.length }))
  // The key of the view: the filters without the period, turned into days
  const { period: _period, ...executionFilters } = EXECUTIONS_DEFAULTS
  const executionsQuery = { ...executionFilters, dateFrom: null, dateTo: null }
  client.setQueryData(stockCountKeys.executions(executionsQuery), page(executions, { total_items: executions.length ? 24 : 0, total_pages: 2 }))
  client.setQueryData(stockCountKeys.executionsTotal, page(executions.slice(0, 1), { total_items: executions.length ? 24 : 0 }))
  client.setQueryData(stockCountKeys.groupOptions, GROUP_OPTIONS)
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
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role },
  })
}

/** The filters write the URL, and the buttons and links show once their routes exist. */
function useStockCountRoutes(tab: 'routines' | 'executions') {
  return () => {
    const router = useRouter()
    if (!router.hasRoute(OVERVIEW_ROUTE_NAME)) router.addRoute({ path: '/contagem', name: OVERVIEW_ROUTE_NAME, component: { render: () => null } })
    for (const route of LATER_ROUTES) if (!router.hasRoute(route.name!)) router.addRoute(route)
    void router.replace({ name: OVERVIEW_ROUTE_NAME, query: tab === 'routines' ? { aba: 'rotinas' } : {} })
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

function screen(options: { role?: Role; tab?: 'routines' | 'executions'; client: () => QueryClient }): Story {
  return {
    decorators: [
      () => {
        withRole(options.role ?? 'admin')
        return {
          components: { BaseTooltipProvider },
          setup: useStockCountRoutes(options.tab ?? 'routines'),
          provide: { [VUE_QUERY_CLIENT]: options.client() },
          template:
            '<BaseTooltipProvider><div class="mx-auto max-w-[1280px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

/** Frame 1 · Visão Geral — Rotinas (admin). */
export const Rotinas = screen({ client: () => filledClient(ROUTINES, EXECUTIONS) })

/** Stock-Count 26 · L03: the first routine counts every item. */
export const RotinaDeTodos = screen({
  client: () => filledClient([{ ...ROUTINES[0]!, all_items: true, groups: [], unique_item_count: 148 }, ...ROUTINES.slice(1)], EXECUTIONS),
})
/** Frame 2 · Visão Geral — Execuções. */
export const Execucoes = screen({ tab: 'executions', client: () => filledClient(ROUTINES, EXECUTIONS) })
/** Frame 9 · no routine yet. */
export const Vazio = screen({ client: () => filledClient([], []) })
/** Frame 9 · the list failed (no API in the Storybook). */
export const Erro = screen({ client: failingClient })
/** Frame 13 · the stockist: only "Nova contagem", no responsible filter, no row menu. */
export const Estoquista = screen({ role: 'stockist', client: () => filledClient(ROUTINES, EXECUTIONS) })
/** Stock-Count 13 · phone: cards, the "+" menu and the "Filtros" panel. */
export const Celular = onViewport(Rotinas, 'phone')
/** Stock-Count 13 · tablet: indicators 2×2 and the narrow table. */
export const Tablet = onViewport(Rotinas, 'tablet')
