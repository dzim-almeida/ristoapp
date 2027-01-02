import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { EXECUTION_ROUTE_NAME, OVERVIEW_ROUTE_NAME, stockCountKeys } from '../constants'
import { executionInProgress, executionItem, RESPONSIBLES, SEMI_ITEM } from '../test-support/fixtures'
import { LATER_ROUTES, onViewport, STORY_VIEWPORTS } from '../test-support/test-utils'
import type { Execution } from '../types'
import ExecutionProgressView from './ExecutionProgressView.vue'

const SELF = { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Carlos André' }
const now = new Date()
const startedAt = new Date(now.getTime() - 2 * 3600 * 1000).toISOString()
const savedAt = new Date(now.getTime() - 15 * 60 * 1000).toISOString()

function filledClient(execution: Execution): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  client.setQueryData(stockCountKeys.execution(execution.id), execution)
  client.setQueryData(stockCountKeys.responsibles, RESPONSIBLES)
  // A semi-prepared item with labels read: "Ler etiquetas" and the labels of the group (Stock-Count 19)
  client.setQueryData(stockCountKeys.allItems(execution.id), [executionItem(), SEMI_ITEM])
  return client
}

function signIn(): void {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { ...SELF, email: 'carlos.andre@seurestaurante.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role: 'admin', is_owner: false },
  })
}

const meta = {
  title: 'StockCount/ExecutionProgressView',
  component: ExecutionProgressView,
  parameters: { layout: 'padded', viewport: { options: STORY_VIEWPORTS }, a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } } },
} satisfies Meta<typeof ExecutionProgressView>

export default meta
type Story = StoryObj<typeof meta>

function screen(execution: Execution): Story {
  return {
    decorators: [
      () => {
        signIn()
        return {
          components: { BaseTooltipProvider },
          setup() {
            const router = useRouter()
            if (!router.hasRoute(OVERVIEW_ROUTE_NAME)) router.addRoute({ path: '/contagem', name: OVERVIEW_ROUTE_NAME, component: { render: () => null } })
            for (const route of LATER_ROUTES) if (!router.hasRoute(route.name!)) router.addRoute(route)
            void router.replace({ name: EXECUTION_ROUTE_NAME, params: { executionId: execution.id } })
          },
          provide: { [VUE_QUERY_CLIENT]: filledClient(execution) },
          template: '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

const base = { started_at: startedAt, last_saved_at: savedAt }

/** Frame 15 · Progresso, the responsible counting. */
export const Progresso = screen(executionInProgress({ ...base, responsible: SELF }))
/** Frame 20 · the admin who is not the responsible. */
export const NaoResponsavel = screen(executionInProgress(base))
/** Frame 19 · sent, waiting for the admin. */
export const Enviada = screen(executionInProgress({ ...base, responsible: SELF, status: 'awaiting_validation' }))
/** Frame 19 · cancelled. */
export const Cancelada = screen(
  executionInProgress({
    ...base,
    responsible: SELF,
    status: 'cancelled',
    cancelled_at: now.toISOString(),
    cancelled_by_name: 'Marcos Silva',
    cancel_reason: 'Contagem aberta por engano.',
  }),
)
/** D8 · the draft. */
export const Rascunho = screen(executionInProgress({ responsible: SELF, status: 'draft', started_at: null, last_saved_at: null }))
/** Stock-Count 13 · phone: the total as a bar fixed at the top. */
export const Celular = onViewport(Progresso, 'phone')
/** Stock-Count 13 · tablet: the groups in two columns. */
export const Tablet = onViewport(Progresso, 'tablet')
