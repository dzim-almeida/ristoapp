import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { COOK_CARD_ROUTE_NAME, MY_COUNTS_ROUTE_NAME, stockCountKeys } from '../constants'
import { cookCard, cookExecutionEntry, page } from '../test-support/fixtures'
import { onViewport, STORY_VIEWPORTS } from '../test-support/test-utils'
import type { CookExecutionListEntry } from '../types'
import CookCountsView from './CookCountsView.vue'

const SELF = { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Iara Costa' }

function signIn(): void {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { ...SELF, email: 'iara.costa@seurestaurante.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role: 'cook', is_owner: false },
  })
}

const meta = {
  title: 'StockCount/CookCountsView',
  component: CookCountsView,
  parameters: { layout: 'padded', viewport: { options: STORY_VIEWPORTS }, a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } } },
} satisfies Meta<typeof CookCountsView>

export default meta
type Story = StoryObj<typeof meta>

function screen(entries: CookExecutionListEntry[]): Story {
  return {
    decorators: [
      () => {
        signIn()
        const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
        client.setQueryData(stockCountKeys.cookExecutions, page(entries))
        return {
          components: { BaseTooltipProvider },
          setup() {
            const router = useRouter()
            if (!router.hasRoute(COOK_CARD_ROUTE_NAME)) {
              router.addRoute({ path: '/contagem/minhas/:executionId/cartoes/:cardId', name: COOK_CARD_ROUTE_NAME, component: { render: () => null } })
            }
            if (!router.hasRoute(MY_COUNTS_ROUTE_NAME)) router.addRoute({ path: '/contagem/minhas', name: MY_COUNTS_ROUTE_NAME, component: { render: () => null } })
          },
          provide: { [VUE_QUERY_CLIENT]: client },
          template: '<BaseTooltipProvider><div class="mx-auto max-w-[640px] bg-app-background p-6"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

const sent = { counted: 6, submitted_at: new Date(Date.now() - 20 * 60 * 1000).toISOString(), submitted_by_name: SELF.name }

/** Two counts: one open with two cards, one with a card already sent. */
export const MinhasContagens = screen([
  cookExecutionEntry({ cards: [cookCard(), cookCard({ id: '3c4d5e6f-7081-4293-a4b5-c6d7e8f9a0b1', name: 'Descartáveis', position: 3, total: 4, counted: 0 })] }),
  cookExecutionEntry({ id: '7c8d9e0f-1a2b-4c3d-8e4f-5a6b7c8d9e0f', code: 'CT-0032', name: 'Estoque seco', display_name: 'Estoque seco', cards: [cookCard({ ...sent })] }),
])
/** The count already sent to the admin. */
export const EnviadaAoAdministrador = screen([cookExecutionEntry({ status: 'awaiting_validation', cards: [cookCard({ ...sent })] })])
/** Nothing assigned to the cook. */
export const Vazia = screen([])
/** Stock-Count 57 · phone: the way the cook uses it. */
export const Celular = onViewport(MinhasContagens, 'phone')
