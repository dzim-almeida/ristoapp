import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { CMV_ROUTE_NAME, CYCLE_ROUTE_NAME, OVERVIEW_ROUTE_NAME, RESULT_ROUTE_NAME, stockCountKeys } from '../constants'
import { CMV_CYCLES, CMV_EMPTY } from '../test-support/fixtures'
import type { CmvCycles } from '../schemas/cmv.schema'
import { STORY_VIEWPORTS } from '../test-support/test-utils'
import PeriodCmvView from './PeriodCmvView.vue'

function signIn(): void {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Carlos André', email: 'carlos@seurestaurante.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role: 'admin', is_owner: false },
  })
}

const meta = {
  title: 'StockCount/PeriodCmvView',
  component: PeriodCmvView,
  parameters: { layout: 'padded', viewport: { options: STORY_VIEWPORTS }, a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } } },
} satisfies Meta<typeof PeriodCmvView>

export default meta
type Story = StoryObj<typeof meta>

/** The period goes in the URL as free dates, so the story shows the data of the fixture. */
function screen(cmv: CmvCycles): Story {
  return {
    decorators: [
      () => {
        signIn()
        const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
        client.setQueryData(stockCountKeys.cmvCycles(cmv.start, cmv.end), cmv)
        return {
          components: { BaseTooltipProvider },
          setup() {
            const router = useRouter()
            const empty = { render: () => null }
            if (!router.hasRoute(OVERVIEW_ROUTE_NAME)) router.addRoute({ path: '/contagem', name: OVERVIEW_ROUTE_NAME, component: empty })
            if (!router.hasRoute(CMV_ROUTE_NAME)) router.addRoute({ path: '/contagem/cmv', name: CMV_ROUTE_NAME, component: empty })
            if (!router.hasRoute(CYCLE_ROUTE_NAME)) router.addRoute({ path: '/contagem/cmv/ciclos/:executionId', name: CYCLE_ROUTE_NAME, component: empty })
            if (!router.hasRoute(RESULT_ROUTE_NAME)) router.addRoute({ path: '/contagem/execucoes/:executionId/resultado', name: RESULT_ROUTE_NAME, component: empty })
            void router.replace({ name: CMV_ROUTE_NAME, query: { modo: 'livre', de: cmv.start, ate: cmv.end } })
          },
          provide: { [VUE_QUERY_CLIENT]: client },
          template: '<BaseTooltipProvider><div class="mx-auto max-w-[1280px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

/** G03a · three closed cycles: one with a partial count and one revised by a reversal. */
export const Ciclos = screen(CMV_CYCLES)
/** G06n · no closed cycle, one incomplete. */
export const SemCiclo = screen(CMV_EMPTY)
