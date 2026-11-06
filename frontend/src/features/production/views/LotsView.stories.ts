import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { useRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import { lotKeys, productionKeys } from '../constants'
import { lotItem, LOTS, LOTS_SUMMARY, page, PRODUCTION_TEST_ROUTES } from '../fixtures'
import type { LotsSummary } from '../types'
import LotsView from './LotsView.vue'

// The frame 533-2 with fictitious lots; the dates move with the clock of the story
const hoursFromNow = (hours: number) => new Date(Date.now() + hours * 3_600_000).toISOString()
const ROWS = [
  { ...LOTS[0]!, expires_at: hoursFromNow(-2) },
  { ...LOTS[1]!, expires_at: hoursFromNow(16) },
  { ...LOTS[2]!, expires_at: hoursFromNow(50) },
  lotItem({
    id: '7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e70',
    code: 'OP-2026-070',
    item: { id: '5a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c41', name: 'Caldo de Frango', category_name: 'Bases', unit: 'l' },
    status: 'depleted',
    balance: '0.000',
    initial_quantity: '15.000',
    label_count: 6,
    expires_at: hoursFromNow(-48),
    created_by_name: 'Ana Clarice',
  }),
]

function filledClient(summary: LotsSummary): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  client.setQueryData(lotKeys.list({ search: '', status: null, categoryId: null, page: 1 }), page(ROWS))
  client.setQueryData(lotKeys.summary, summary)
  client.setQueryData(productionKeys.itemCategoryOptions, [{ id: '9a8b7c6d-5e4f-4a3b-8c2d-1e0f9a8b7c6d', name: 'Molhos' }])
  return client
}

function useProductionRoutes(): void {
  const router = useRouter()
  for (const [path, name] of PRODUCTION_TEST_ROUTES) {
    if (!router.hasRoute(name)) router.addRoute({ path, name, component: { render: () => null } })
  }
}

const meta = {
  title: 'Production/LotsView',
  component: LotsView,
  parameters: { layout: 'padded', a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } } },
} satisfies Meta<typeof LotsView>

export default meta
type Story = StoryObj<typeof meta>

function screen(summary: LotsSummary): Story {
  return {
    decorators: [
      () => ({
        components: { BaseTooltipProvider },
        setup: useProductionRoutes,
        provide: { [VUE_QUERY_CLIENT]: filledClient(summary) },
        template: '<BaseTooltipProvider><div class="mx-auto max-w-[1280px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
      }),
    ],
  }
}

export const Lots = screen(LOTS_SUMMARY)
export const WithUnlotted = screen({ ...LOTS_SUMMARY, unlotted_items_count: 2 })
