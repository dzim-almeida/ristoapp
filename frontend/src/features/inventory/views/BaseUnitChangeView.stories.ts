import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { inventoryKeys } from '../constants'
import type { Item } from '../types'
import BaseUnitChangeView from './BaseUnitChangeView.vue'

const ITEM: Item = {
  id: '65fe7946-bb26-4a36-9c59-322acdeb072b',
  name: 'Milho em conserva',
  sku: null,
  description: null,
  category: { id: 'd23fab43-c70f-473b-ac39-629e6694bb38', name: 'Secos', is_active: true },
  group: { id: '9b2f1c3a-5d4e-4f60-8a71-0c2d3e4f5a6b', name: 'Geral', is_system: false },
  unit: 'kg',
  base_unit: 'g',
  min_stock: '5.000',
  max_stock: '30.000',
  stock: '12.000',
  stock_level: 'ideal',
  average_cost: '10.7500',
  last_purchase_cost: '10.7500',
  stock_value: '129.00',
  is_active: true,
  is_newly_created: true,
  last_counted_at: null,
  kind: 'raw',
  correction_factor: '1.00',
  is_resale: false,
  packages: [],
  created_at: '2026-10-08T17:00:37Z',
  updated_at: '2026-10-08T17:00:37Z',
}

const meta = {
  title: 'Inventory/BaseUnitChangeView',
  component: BaseUnitChangeView,
  args: { itemId: ITEM.id },
  parameters: {
    layout: 'padded',
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
  decorators: [
    (_story, context) => {
      const item = (context.parameters as { item?: Item }).item ?? ITEM
      const pinia = createPinia()
      setActivePinia(pinia)
      useAuthStore(pinia).setSession({
        access_token: 'story',
        token_type: 'bearer',
        user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Rafael Souza', email: 'rafael.souza@seurestaurante.com' },
        company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role: 'stockist' },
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
} satisfies Meta<typeof BaseUnitChangeView>

export default meta
type Story = StoryObj<typeof meta>

export const Default: Story = {}

/** With movements: the alert, without the form. */
export const Blocked: Story = { parameters: { item: { ...ITEM, is_newly_created: false } } }
