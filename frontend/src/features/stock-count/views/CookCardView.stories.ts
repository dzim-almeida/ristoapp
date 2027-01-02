import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { COOK_CARD_ROUTE_NAME, ITEMS_PAGE_SIZE, MY_COUNTS_ROUTE_NAME, stockCountKeys } from '../constants'
import { cookCard, cookExecution, cookItem, page, PENDING_ITEM } from '../test-support/fixtures'
import { onViewport, STORY_VIEWPORTS } from '../test-support/test-utils'
import type { CookExecution, ExecutionItem } from '../types'
import CookCardView from './CookCardView.vue'

const SELF = { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Iara Costa' }
const ITEMS = [cookItem(), { ...PENDING_ITEM, other_executions: undefined } as unknown as ExecutionItem]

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
  title: 'StockCount/CookCardView',
  component: CookCardView,
  parameters: { layout: 'padded', viewport: { options: STORY_VIEWPORTS }, a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } } },
} satisfies Meta<typeof CookCardView>

export default meta
type Story = StoryObj<typeof meta>

function screen(execution: CookExecution, items: ExecutionItem[] = ITEMS): Story {
  const card = execution.cards[0]!
  return {
    decorators: [
      () => {
        signIn()
        const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
        client.setQueryData(stockCountKeys.cookExecution(execution.id), execution)
        const query = { groupId: card.id, status: null, search: '', page: 1, pageSize: ITEMS_PAGE_SIZE }
        client.setQueryData(stockCountKeys.items(execution.id, query), page(items))
        return {
          components: { BaseTooltipProvider },
          setup() {
            const router = useRouter()
            if (!router.hasRoute(MY_COUNTS_ROUTE_NAME)) router.addRoute({ path: '/contagem/minhas', name: MY_COUNTS_ROUTE_NAME, component: { render: () => null } })
            if (!router.hasRoute(COOK_CARD_ROUTE_NAME)) {
              router.addRoute({ path: '/contagem/minhas/:executionId/cartoes/:cardId', name: COOK_CARD_ROUTE_NAME, component: { render: () => null } })
            }
            void router.replace({ name: COOK_CARD_ROUTE_NAME, params: { executionId: execution.id, cardId: card.id } })
          },
          provide: { [VUE_QUERY_CLIENT]: client },
          template: '<BaseTooltipProvider><div class="mx-auto max-w-[640px] bg-app-background p-6"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

/** The card in progress: blind, no balance, "Enviar grupo" at the foot. */
export const MedindoOCartao = screen(cookExecution())
/** The card sent by the cook, read only. */
export const CartaoEnviado = screen(
  cookExecution({ cards: [cookCard({ counted: 6, submitted_at: new Date(Date.now() - 20 * 60 * 1000).toISOString(), submitted_by_name: SELF.name })] }),
)
/** Stock-Count 57 · phone. */
export const Celular = onViewport(MedindoOCartao, 'phone')
