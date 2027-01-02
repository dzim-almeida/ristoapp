import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { CHEESE, NEW_CHEESE } from '../components/unit-change.fixtures'
import { inventoryKeys } from '../constants'
import type { Item } from '../types'
import UnitChangeView from './UnitChangeView.vue'

const meta = {
  title: 'Inventory/UnitChangeView',
  component: UnitChangeView,
  args: { itemId: CHEESE.id },
  parameters: {
    layout: 'padded',
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
  decorators: [
    (_story, context) => {
      const item = (context.parameters as { item?: Item }).item ?? CHEESE
      const pinia = createPinia()
      setActivePinia(pinia)
      useAuthStore(pinia).setSession({
        access_token: 'story',
        token_type: 'bearer',
        user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Rafael Souza', email: 'rafael.souza@seurestaurante.com' },
        company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role: 'admin', is_owner: false },
      })
      const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
      client.setQueryData(inventoryKeys.item(item.id), item)
      return {
        components: { BaseTooltipProvider },
        setup: () => {
          const router = useRouter()
          if (!router.hasRoute('estoque-insumo')) {
            router.addRoute({ path: '/estoque', name: 'estoque-visao-geral', component: { render: () => null } })
            router.addRoute({ path: '/estoque/insumos/:itemId', name: 'estoque-insumo', component: { render: () => null } })
          }
          return {}
        },
        provide: { [VUE_QUERY_CLIENT]: client },
        template: '<BaseTooltipProvider><div class="bg-app-background p-8"><story /></div></BaseTooltipProvider>',
      }
    },
  ],
} satisfies Meta<typeof UnitChangeView>

export default meta
type Story = StoryObj<typeof meta>

export const Default: Story = {}

/** The unit of this one was already changed: the way to the new item, without the form. */
export const Replaced: Story = {
  parameters: { item: { ...CHEESE, is_active: false, replaced_by: { id: NEW_CHEESE.id, name: 'Queijo', unit: 'un' } } },
}
