import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { separationKeys } from '../constants'
import { page, PRODUCTION_TEST_ROUTES, SEPARATIONS, SEPARATIONS_SUMMARY } from '../fixtures'
import type { SeparationGroup } from '../types'
import SeparationView from './SeparationView.vue'

// The preview "Separação"; the dates move with the clock of the story
const minutesAgo = (minutes: number) => new Date(Date.now() - minutes * 60_000).toISOString()
const hoursFromNow = (hours: number) => new Date(Date.now() + hours * 3_600_000).toISOString()
const GROUPS: SeparationGroup[] = SEPARATIONS.map((group, index) => ({
  ...group,
  entries: group.entries.map((entry, position) => ({
    ...entry,
    separated_at: minutesAgo([35, 70, 20, 300, 120][index + position] ?? 30),
    lot: entry.lot ? { ...entry.lot, expires_at: hoursFromNow(entry.status === 'expired' ? -0.7 : entry.status === 'expiring' ? 9 : 50) } : null,
  })),
}))

function filledClient(): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  client.setQueryData(separationKeys.list({ search: '', status: null, page: 1 }), page(GROUPS))
  client.setQueryData(separationKeys.summary, SEPARATIONS_SUMMARY)
  client.setQueryData(separationKeys.unlottedItems(''), [])
  return client
}

function useProductionRoutes(): void {
  const router = useRouter()
  for (const [path, name] of PRODUCTION_TEST_ROUTES) {
    if (!router.hasRoute(name)) router.addRoute({ path, name, component: { render: () => null } })
  }
}

const meta = {
  title: 'Production/SeparationView',
  component: SeparationView,
  parameters: { layout: 'padded', a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } } },
} satisfies Meta<typeof SeparationView>

export default meta
type Story = StoryObj<typeof meta>

export const Separation: Story = {
  decorators: [
    () => {
      const pinia = createPinia()
      setActivePinia(pinia)
      useAuthStore(pinia).setSession({
        access_token: 'story',
        token_type: 'bearer',
        user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Ana Souza', email: 'ana.souza@seurestaurante.com' },
        company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Restaurante Bella Massa', role: 'cook' },
      })
      return {
        components: { BaseTooltipProvider },
        setup: useProductionRoutes,
        provide: { [VUE_QUERY_CLIENT]: filledClient() },
        template: '<BaseTooltipProvider><div class="mx-auto max-w-[1280px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
      }
    },
  ],
}
