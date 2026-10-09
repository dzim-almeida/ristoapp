import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'

import { inventoryKeys } from '../constants'
import type { ItemListEntry, ItemsSummary, Paginated } from '../types'
import InventoryView from './InventoryView.vue'

const SECOS = { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d71', name: 'Secos', is_active: true }
const HORTI = { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d72', name: 'Hortifrúti', is_active: true }
const CARNES = { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d73', name: 'Carnes', is_active: true }
const ANTIGA = { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d74', name: 'Congelados', is_active: false }

// Sample data with every level, an inactive item and an inactive category (fictitious)
const ITEMS: ItemListEntry[] = [
  { id: '00000000-0000-4000-8000-000000000001', name: 'Açúcar refinado', sku: 'PROD-0101', category: SECOS, unit: 'kg', valuation_method: 'moving_average', stock: '0.000', min_stock: '5.000', stock_level: 'out_of_stock', current_cost: '4.2000', stock_value: '0.00', is_active: true },
  { id: '00000000-0000-4000-8000-000000000002', name: 'Tomate Cereja Orgânico', sku: 'PROD-0112', category: HORTI, unit: 'kg', valuation_method: 'moving_average', stock: '1.500', min_stock: '5.000', stock_level: 'critical', current_cost: '18.2000', stock_value: '27.30', is_active: true },
  { id: '00000000-0000-4000-8000-000000000003', name: 'Leite integral', sku: null, category: SECOS, unit: 'l', valuation_method: 'last_purchase', stock: '8.000', min_stock: '10.000', stock_level: 'low', current_cost: '5.4900', stock_value: '43.92', is_active: true },
  { id: '00000000-0000-4000-8000-000000000004', name: 'Milho em conserva', sku: 'PRD-00124', category: SECOS, unit: 'kg', valuation_method: 'moving_average', stock: '12.000', min_stock: '5.000', stock_level: 'ideal', current_cost: '10.7500', stock_value: '129.00', is_active: true },
  { id: '00000000-0000-4000-8000-000000000005', name: 'Peito de frango', sku: 'PROD-0042', category: CARNES, unit: 'g', valuation_method: 'moving_average', stock: '45500.000', min_stock: '20000.000', stock_level: 'excess', current_cost: '0.0198', stock_value: '900.90', is_active: true },
  { id: '00000000-0000-4000-8000-000000000006', name: 'Polpa de açaí', sku: null, category: ANTIGA, unit: 'un', valuation_method: 'moving_average', stock: '6.000', min_stock: '2.000', stock_level: 'ideal', current_cost: null, stock_value: '0.00', is_active: false },
]

const SUMMARY: ItemsSummary = { total_stock_value: '72480.50', active_items: 482, below_minimum: 12, active_categories: 14 }

/** A query client already holding the data: the story never calls the API. */
function filledClient(role: Role): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  const isCook = role === 'cook'
  const items = ITEMS.map((item) => (isCook ? { ...item, current_cost: null, stock_value: null } : item))
  const page: Paginated<ItemListEntry> = { data: items, meta: { page: 1, page_size: 20, total_items: 124, total_pages: 7 } }
  client.setQueryData(inventoryKeys.items({ search: '', categoryId: null, status: 'all', level: null, page: 1 }), page)
  client.setQueryData(inventoryKeys.summary, { ...SUMMARY, total_stock_value: isCook ? null : SUMMARY.total_stock_value })
  client.setQueryData(inventoryKeys.categoryOptions, [CARNES, HORTI, SECOS].map(({ id, name }) => ({ id, name })))
  return client
}

function withSession(role: Role): void {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Rafael Souza', email: 'rafael.souza@seurestaurante.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role },
  })
}

/**
 * The item names, "Ver detalhes", "Novo Insumo" and "Categorias" link to the other inventory
 * pages: without these routes a page re-rendered after a filter change broke on "No match".
 */
function useInventoryRoutes(): void {
  const router = useRouter()
  for (const [path, name] of [
    ['/estoque', 'estoque-visao-geral'],
    ['/estoque/categorias', 'estoque-categorias'],
    ['/estoque/insumos/novo', 'estoque-insumo-novo'],
    ['/estoque/insumos/:itemId', 'estoque-insumo'],
  ] as const) {
    if (!router.hasRoute(name)) router.addRoute({ path, name, component: { render: () => null } })
  }
}

const meta = {
  title: 'Inventory/InventoryView',
  component: InventoryView,
  parameters: {
    layout: 'padded',
    // Menus and dialogs are teleported to <body>
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
} satisfies Meta<typeof InventoryView>

export default meta
type Story = StoryObj<typeof meta>

function screen(role: Role): Story {
  return {
    decorators: [
      () => {
        withSession(role)
        return {
          components: { BaseTooltipProvider },
          setup: useInventoryRoutes,
          provide: { [VUE_QUERY_CLIENT]: filledClient(role) },
          template:
            '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

export const Admin = screen('admin')
export const Cook = screen('cook')
