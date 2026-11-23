import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import type { Role } from '@/features/auth/types'
import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { inventoryKeys, SALES_STATUS_KEY } from '../constants'
import { inventoryService } from '../service'
import type { HistoryEntry, Item, ItemLot, SalesStatus } from '../types'
import ItemDetailView from './ItemDetailView.vue'

const SECOS = { id: 'd23fab43-c70f-473b-ac39-629e6694bb38', name: 'Secos' }

const ITEM: Item = {
  id: '65fe7946-bb26-4a36-9c59-322acdeb072b',
  name: 'Milho em conserva',
  sku: 'PRD-00124',
  description: 'Lata de milho verde, peso drenado.',
  category: { ...SECOS, is_active: true },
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
  reserved_quantity: '0.000',
  free_quantity: '0.000',
  reservations: [],
  kind: 'raw',
  correction_factor: '1.00',
  is_resale: false,
  packages: [
    { id: '11111111-1111-4111-8111-111111111111', name: 'Lata', factor: '1200.0000', factor_display: '1.200', is_active: true, in_use: true },
    { id: '22222222-2222-4222-8222-222222222222', name: 'Caixa', factor: '14400.0000', factor_display: '14.400', is_active: true, in_use: false },
    { id: '33333333-3333-4333-8333-333333333333', name: 'Saco', factor: '5000.0000', factor_display: '5.000', is_active: false, in_use: false },
  ],
  created_at: '2026-10-08T17:00:37Z',
  updated_at: '2026-10-08T17:00:37Z',
}

const entry = (index: number, overrides: Partial<HistoryEntry>): HistoryEntry => ({
  id: `00000000-0000-4000-8000-${String(index).padStart(12, '0')}`,
  entity_type: 'item',
  entity_id: ITEM.id,
  entity_name: ITEM.name,
  action: 'update',
  changes: null,
  actor_name: 'Rafael Souza',
  created_at: `2026-10-0${8 - Math.min(index, 7)}T14:3${index}:00Z`,
  ...overrides,
})

const HISTORY: HistoryEntry[] = [
  entry(0, { entity_type: 'package', entity_name: 'Lata', changes: { factor: { from: '1250.0000', to: '1200.0000' } } }),
  entry(1, { changes: { min_stock: { from: '4000.0000', to: '5000.0000' }, max_stock: { from: '20000.0000', to: '30000.0000' } } }),
  entry(2, { entity_type: 'package', entity_name: 'Saco', action: 'deactivate' }),
  entry(3, { action: 'create' }),
]

interface StoryParameters {
  role?: Role
  item?: Item
  lots?: ItemLot[]
  salesStatus?: SalesStatus | null
}

/** "Voltar para Estoque" and the actions go to the other inventory pages. */
function useInventoryRoutes(): void {
  const router = useRouter()
  for (const [path, name] of [
    ['/estoque', 'estoque-visao-geral'],
    ['/estoque/insumos/:itemId', 'estoque-insumo'],
    ['/estoque/insumos/:itemId/unidade-base', 'estoque-insumo-unidade-base'],
    // The reservations link to the production orders (Inventory 15)
    ['/producao/:orderId', 'producao-ordem'],
    ['/producao/lotes', 'producao-lotes'],
    ['/producao/lotes/:lotId', 'producao-lote'],
    ['/fichas-tecnicas/:recipeId', 'ficha-tecnica'],
  ] as const) {
    if (!router.hasRoute(name)) router.addRoute({ path, name, component: { render: () => null } })
  }
}

const meta = {
  title: 'Inventory/ItemDetailView',
  component: ItemDetailView,
  args: { itemId: ITEM.id },
  parameters: {
    layout: 'padded',
    // Menus and dialogs are teleported to <body>
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
  decorators: [
    (_story, context) => {
      const { role = 'admin', item = ITEM, lots = [] } = context.parameters as StoryParameters
      const pinia = createPinia()
      setActivePinia(pinia)
      useAuthStore(pinia).setSession({
        access_token: 'story',
        token_type: 'bearer',
        user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Rafael Souza', email: 'rafael.souza@seurestaurante.com' },
        company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role },
      })
      const shown = role === 'cook' ? { ...item, average_cost: null, last_purchase_cost: null, stock_value: null } : item
      // No API in the story: the cache already holds the item, the history and the options
      const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
      client.setQueryData(inventoryKeys.item(item.id), shown)
      client.setQueryData(inventoryKeys.history(item.id, 1), {
        data: HISTORY,
        meta: { page: 1, page_size: 10, total_items: HISTORY.length, total_pages: 1 },
      })
      client.setQueryData(inventoryKeys.categoryOptions, [SECOS])
      client.setQueryData(inventoryKeys.itemLots(item.id), lots)
      client.setQueryData(inventoryKeys.recipeByItem(item.id), {
        recipe: { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e', code: 'REC-001', name: item.name, is_active: true },
        unit: item.unit,
        cost_per_unit: '3.2000',
      })
      const { salesStatus = null } = context.parameters as StoryParameters
      // Without a status the stale caption stays out (Inventory 26 D3)
      if (salesStatus) client.setQueryData(SALES_STATUS_KEY, salesStatus)
      inventoryService.findSimilarItems = async () => []
      return {
        components: { BaseTooltipProvider },
        setup: () => {
          useInventoryRoutes()
          return {}
        },
        provide: { [VUE_QUERY_CLIENT]: client },
        template: '<BaseTooltipProvider><div class="bg-app-background p-8"><story /></div></BaseTooltipProvider>',
      }
    },
  ],
} satisfies Meta<typeof ItemDetailView>

export default meta
type Story = StoryObj<typeof meta>

/** Newly created: the menu offers changing the base unit and deleting. */
export const AdminNewlyCreated: Story = {}

/** With movements: the menu explains why only deactivating is left. */
export const AdminWithMovements: Story = { parameters: { item: { ...ITEM, is_newly_created: false, stock_level: 'low' } } }

/** The rule cards are read-only, with the hint. */
export const Stockist: Story = { parameters: { role: 'stockist' } }

/** Two cards, read-only fields, no actions. */
export const Cook: Story = { parameters: { role: 'cook' } }

export const Inactive: Story = { parameters: { item: { ...ITEM, is_active: false } } }

/** Reserved by two production orders, with the balance below the reserved stock (Inventory 15). */
export const WithReservations: Story = {
  parameters: {
    item: {
      ...ITEM,
      is_newly_created: false,
      reserved_quantity: '13.000',
      free_quantity: '0.000',
      reservations: [
        {
          origin: 'production',
          reference_id: '0b7a9c1e-2f3d-4a5b-8c6d-7e8f9a0b1c01',
          reference_code: 'OP-2026-084',
          quantity: '10.000',
          created_at: '2026-10-29T16:00:00Z',
        },
        {
          origin: 'production',
          reference_id: '0b7a9c1e-2f3d-4a5b-8c6d-7e8f9a0b1c02',
          reference_code: 'OP-2026-085',
          quantity: '3.000',
          created_at: '2026-10-29T17:00:00Z',
        },
      ],
    },
  },
}

const inHours = (hours: number) => new Date(Date.now() + hours * 3_600_000).toISOString()
const lot = (code: string, fields: Partial<ItemLot>): ItemLot => ({
  id: `7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e${code.slice(-2)}`,
  code,
  produced_at: inHours(-60),
  expires_at: inHours(9),
  status: 'valid',
  conservation_mode: { name: 'Refrigerado', temperature_range: 'até 4 °C' },
  balance: '5.000',
  separated_quantity: '2.000',
  ...fields,
})

/** Inventory 20: the "Lotes" block of a semi-prepared item (preview "Detalhe do Insumo - Lotes"). */
export const SemiPreparedWithLots: Story = {
  parameters: {
    item: {
      ...ITEM,
      name: 'Molho de Tomate Base',
      kind: 'semi_prepared',
      unit: 'l',
      base_unit: 'ml',
      stock: '17.000',
      is_newly_created: false,
      unlotted_quantity: '2.000',
      expired_quantity: '2.500',
      separated_quantity: '6.000',
    },
    lots: [
      lot('OP-2026-079', { status: 'expiring', balance: '5.000', separated_quantity: '2.000' }),
      lot('OP-2026-084', { expires_at: inHours(50), balance: '7.500', separated_quantity: '4.000' }),
      lot('OP-2026-071', { status: 'expired', expires_at: inHours(-90), balance: '2.500', separated_quantity: '0.000' }),
    ],
  },
}

/** The caption under "Saldo atual": sales posted 9 days ago (Inventory 26). */
export const ComLegenda: Story = {
  parameters: {
    salesStatus: {
      posted_until: '2026-11-09',
      last_confirmed_at: '2026-11-10T09:12:00-03:00',
      rhythm: 'weekly',
      today: '2026-11-18',
      days_behind: 9,
      overdue: true,
    },
  },
}
