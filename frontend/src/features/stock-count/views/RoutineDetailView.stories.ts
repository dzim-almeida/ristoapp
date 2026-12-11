import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { OVERVIEW_ROUTE_NAME, ROUTINE_ROUTE_NAME, stockCountKeys } from '../constants'
import { ALL_ITEMS_ROUTINE, DAVI, execution, executionDetail, page, RESPONSIBLES, routineDetail } from '../test-support/fixtures'
import { HISTORY_DEFAULTS } from '../schemas/filters.schema'
import { LATER_ROUTES, onViewport, STORY_VIEWPORTS } from '../test-support/test-utils'
import type { ExecutionListEntry, Routine } from '../types'
import { historyDays, localToday } from '../utils'
import RoutineDetailView from './RoutineDetailView.vue'

const TODAY = localToday(new Date())
const OPEN = execution({ scheduled_for: TODAY, started_at: new Date().toISOString(), created_at: new Date().toISOString() })
const HISTORY: ExecutionListEntry[] = [
  OPEN,
  execution({
    id: 'c6d7e8f9-a0b1-4c2d-8e3f-4a5b6c7d8e9f',
    code: 'CT-0027',
    status: 'completed',
    scheduled_for: '2026-11-17',
    progress: { total: 15, counted: 15, pending: 0, excluded: 0 },
    validated_at: '2026-11-17T18:30:00Z',
    accuracy: '93.00',
  }),
  execution({
    id: 'd7e8f9a0-b1c2-4d3e-8f4a-5b6c7d8e9fa0',
    code: 'CT-0023',
    status: 'completed',
    scheduled_for: '2026-11-10',
    responsible: DAVI,
    progress: { total: 15, counted: 15, pending: 0, excluded: 0 },
    validated_at: '2026-11-10T18:10:00Z',
    accuracy: '100.00',
  }),
  execution({
    id: 'e8f9a0b1-c2d3-4e4f-8a5b-6c7d8e9fa0b1',
    code: 'CT-0019',
    status: 'cancelled',
    day_cancelled: true,
    scheduled_for: '2026-11-03',
    cancelled_at: '2026-11-03T15:00:00Z',
  }),
  execution({
    id: 'f9a0b1c2-d3e4-4f5a-8b6c-7d8e9fa0b1c2',
    code: 'CT-0015',
    status: 'completed',
    scheduled_for: '2026-10-27',
    progress: { total: 15, counted: 14, pending: 0, excluded: 1 },
    validated_at: '2026-10-27T18:45:00Z',
    accuracy: '86.00',
  }),
]

const ACTIVE = routineDetail({
  name: 'Contagem Semanal de Bebidas',
  instructions: 'Conferir garrafas fechadas na geladeira do salão, barris sob a chopeira e engradados lacrados no mezanino.',
  open_execution: { id: OPEN.id, code: OPEN.code, status: 'in_progress' },
  startable_date: TODAY,
  can_start: false,
})
const PAUSED = routineDetail({ name: 'Contagem Semanal de Bebidas', status: 'paused', startable_date: null, can_start: false })

function filledClient(routine: Routine, history: ExecutionListEntry[]): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  client.setQueryData(stockCountKeys.routine(routine.id), routine)
  client.setQueryData(stockCountKeys.responsibles, RESPONSIBLES)
  client.setQueryData(stockCountKeys.execution(OPEN.id), executionDetail({ ...OPEN }))
  const query = {
    routineId: routine.id,
    search: '',
    origin: null,
    responsibleId: HISTORY_DEFAULTS.responsibleId,
    status: HISTORY_DEFAULTS.status,
    page: 1,
    ...historyDays(HISTORY_DEFAULTS.period, new Date()),
  }
  client.setQueryData(stockCountKeys.routineHistory(routine.id, query), page(history, { total_items: 12 }))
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

const meta = {
  title: 'StockCount/RoutineDetailView',
  component: RoutineDetailView,
  parameters: { layout: 'padded', viewport: { options: STORY_VIEWPORTS }, a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } } },
} satisfies Meta<typeof RoutineDetailView>

export default meta
type Story = StoryObj<typeof meta>

function screen(routine: Routine, history: ExecutionListEntry[]): Story {
  return {
    decorators: [
      () => {
        withAdmin()
        return {
          components: { BaseTooltipProvider },
          setup() {
            const router = useRouter()
            if (!router.hasRoute(OVERVIEW_ROUTE_NAME)) router.addRoute({ path: '/contagem', name: OVERVIEW_ROUTE_NAME, component: { render: () => null } })
            for (const route of LATER_ROUTES) if (!router.hasRoute(route.name!)) router.addRoute(route)
            void router.replace({ name: ROUTINE_ROUTE_NAME, params: { routineId: routine.id } })
          },
          provide: { [VUE_QUERY_CLIENT]: filledClient(routine, history) },
          template: '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

/** Frame 8 · Rotina — Detalhes, with the open execution. */
export const Detalhes = screen(ACTIVE, HISTORY)
/** Frame 12 · the paused routine, its history visible. */
export const Pausada = screen(PAUSED, HISTORY.slice(1))
/** Frame 12 · a new routine without executions. */
export const HistoricoVazio = screen(routineDetail(), [])
/** Stock-Count 26 · L02: the routine of all items, "O que conta" with the total of today. */
export const TodosOsInsumos = screen(ALL_ITEMS_ROUTINE, [])
/** Stock-Count 13 · phone: the history as cards. */
export const Celular = onViewport(Detalhes, 'phone')
/** Stock-Count 13 · tablet: the configuration 2×2, without the items column. */
export const Tablet = onViewport(Detalhes, 'tablet')
