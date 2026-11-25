import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { ref } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { movementsKeys } from '../constants'
import { ITEM_ID, movementItem } from '../fixtures'
import MovementCostSection from './MovementCostSection.vue'
import MovementDrawer from './MovementDrawer.vue'
import MovementQuantityField from './MovementQuantityField.vue'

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
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role: 'stockist' },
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

/** The panel open on "Entrada": type "fil" in the item search to choose the filet. */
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

/** The quantity and cost blocks of an outgoing movement above the balance (45,5 kg). */
export const SaidaComSaldoInsuficiente: Story = {
  render: () => ({
    components: { MovementQuantityField, MovementCostSection },
    setup: () => ({ item: movementItem(), unit: ref('kg'), quantity: ref('50') }),
    template: `
      <div class="flex max-w-md flex-col gap-6 p-6">
        <MovementQuantityField :item="item" v-model:unit="unit" v-model:quantity="quantity" label="Saída" :outgoing="true" />
        <MovementCostSection kind="production_use" direction="increase" :item="item" :unit="unit" :quantity="quantity" cost-mode="unit_price" :cost="null" />
      </div>`,
  }),
}

/** An increase adjustment: the price starts at the average cost (decision 21). */
export const Ajuste: Story = {
  render: () => ({
    components: { MovementQuantityField, MovementCostSection },
    setup: () => ({ item: movementItem(), unit: ref('kg'), quantity: ref('2'), cost: ref<string | null>(null) }),
    template: `
      <div class="flex max-w-md flex-col gap-6 p-6">
        <MovementQuantityField :item="item" v-model:unit="unit" v-model:quantity="quantity" label="Ajuste" :outgoing="false" />
        <MovementCostSection kind="stock_adjustment" direction="increase" :item="item" :unit="unit" :quantity="quantity" cost-mode="unit_price" v-model:cost="cost" />
      </div>`,
  }),
}

// --- Transactions 14: the Saída of a semi-prepared item with a lot -----------------------------

const SEMI_ID = '5a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d'
const inHours = (hours: number) => new Date(Date.now() + hours * 3_600_000).toISOString()
const lotOf = (code: string, hours: number, status: 'valid' | 'expiring', balance: string, separated: string) => ({
  id: `7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e${code.slice(-2)}`,
  code,
  item: { id: SEMI_ID, name: 'Molho de Tomate Base' },
  expires_at: inHours(hours),
  status,
  balance,
  separated_quantity: separated,
  conservation_mode: { name: 'Refrigerado', temperature_range: 'até 4 °C' },
})

/** Preview "Saída com Lote": the lot chosen, the earlier one warned, the free line and the note. */
export const SaidaComLote: Story = {
  decorators: [
    () => {
      withSession()
      const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
      client.setQueryData(
        movementsKeys.item(SEMI_ID),
        movementItem({
          id: SEMI_ID,
          name: 'Molho de Tomate Base',
          sku: null,
          unit: 'l',
          base_unit: 'ml',
          stock: '17.000',
          kind: 'semi_prepared',
          packages: [],
          free_quantity: '8.500',
          separated_quantity: '6.000',
          expired_quantity: '2.500',
        }),
      )
      client.setQueryData(['inventory', 'movements', 'item-lots', SEMI_ID], [
        lotOf('OP-2026-079', 9, 'expiring', '5.000', '2.000'),
        lotOf('OP-2026-084', 50, 'valid', '7.500', '4.000'),
      ])
      return {
        components: { BaseTooltipProvider },
        provide: { [VUE_QUERY_CLIENT]: client },
        template: '<BaseTooltipProvider><story /></BaseTooltipProvider>',
      }
    },
  ],
  render: () => ({
    components: { MovementDrawer },
    setup: () => ({ open: ref(true), preset: { kind: 'exit' as const, itemId: SEMI_ID, lotId: '7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e84' } }),
    template: '<MovementDrawer v-model:open="open" :preset="preset" />',
  }),
}

// --- Transactions 19: "Ajustar estoque" of a stock count ------------------------------------------

/** The panel opened by ?novo=ajuste: Ajuste, "Retirar", the filet, 7 kg and "Contagem CT-0031". */
export const AjustePreenchido: Story = {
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
  render: () => ({
    components: { MovementDrawer },
    setup: () => ({
      open: ref(true),
      preset: { kind: 'adjustment' as const, itemId: ITEM_ID, direction: 'decrease' as const, quantity: '7', reason: 'Contagem CT-0031' },
    }),
    template: '<MovementDrawer v-model:open="open" :preset="preset" />',
  }),
}

