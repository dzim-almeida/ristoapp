import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { ref } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { movementsKeys } from '../constants'
import { ITEM_ID, movementItem } from '../fixtures'
import MovementDrawer from './MovementDrawer.vue'

/** Suggestions for "fil" and the detail of the filet already cached: the story never calls the API. */
function filledClient(): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  client.setQueryData(movementsKeys.itemSearch('fil'), [
    { id: ITEM_ID, name: 'Filé mignon', sku: 'PROD-0012', category: { name: 'Carnes' }, unit: 'kg', stock: '45.500' },
  ])
  client.setQueryData(movementsKeys.item(ITEM_ID), movementItem())
  return client
}

function withSession(): void {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Rafael Souza', email: 'rafael.souza@seurestaurante.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role: 'stockist', is_owner: false },
  })
}

const meta = {
  title: 'Movements/MovementDrawer',
  component: MovementDrawer,
  parameters: {
    layout: 'fullscreen',
    // The panel is teleported to <body>
    a11y: {
      context: 'body',
      config: {
        rules: [
          { id: 'region', enabled: false },
          { id: 'landmark-one-main', enabled: false },
          { id: 'page-has-heading-one', enabled: false },
        ],
      },
    },
  },
  args: { open: true },
} satisfies Meta<typeof MovementDrawer>

export default meta
type Story = StoryObj<typeof meta>

/** "Nova Entrada" (J02): type "fil" in the item search to choose the filet. */
export const Entrada: Story = {
  decorators: [
    () => {
      withSession()
      return {
        components: { BaseTooltipProvider },
        provide: { [VUE_QUERY_CLIENT]: filledClient() },
        template: '<BaseTooltipProvider><story /></BaseTooltipProvider>',
      }
    },
  ],
  render: (args) => ({
    components: { MovementDrawer },
    setup: () => ({ args, open: ref(true) }),
    template: '<MovementDrawer v-model:open="open" />',
  }),
}
