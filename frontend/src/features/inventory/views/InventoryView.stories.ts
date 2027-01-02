import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'

import { inventoryKeys } from '../constants'
import type { GroupDetail, GroupFilterOption, ItemListEntry, ItemsSummary, Paginated } from '../types'
import InventoryView from './InventoryView.vue'

// "contado há X dias" of each row and the banner of the last complete count (Inventory 32)
const daysAgo = (days: number) => new Date(Date.now() - days * 86_400_000).toISOString()

const SECOS = { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d71', name: 'Secos', is_active: true }
const HORTI = { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d72', name: 'Hortifrúti', is_active: true }
const CARNES = { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d73', name: 'Carnes', is_active: true }
const ANTIGA = { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d74', name: 'Congelados', is_active: false }

// Sample data with every level, an inactive item and an inactive category (fictitious)
const ITEMS: ItemListEntry[] = [
  { id: '00000000-0000-4000-8000-000000000001', name: 'Açúcar refinado', sku: 'PROD-0101', category: SECOS, group: { id: '9b2f1c3a-5d4e-4f60-8a71-0c2d3e4f5a6b', name: 'Geral', is_system: false }, unit: 'kg', stock: '0.000', min_stock: '5.000', stock_level: 'out_of_stock', average_cost: '4.2000', stock_value: '0.00', is_active: true, kind: 'raw', correction_factor: '1.00', is_resale: false, last_counted_at: daysAgo(2) },
  { id: '00000000-0000-4000-8000-000000000002', name: 'Tomate Cereja Orgânico', sku: 'PROD-0112', category: HORTI, group: { id: '9b2f1c3a-5d4e-4f60-8a71-0c2d3e4f5a6b', name: 'Geral', is_system: false }, unit: 'kg', stock: '1.500', min_stock: '5.000', stock_level: 'critical', average_cost: '18.2000', stock_value: '27.30', is_active: true, kind: 'raw', correction_factor: '1.00', is_resale: false, last_counted_at: daysAgo(9) },
  // A resale item (Inventory 25): sold as it comes, in units
  { id: '00000000-0000-4000-8000-000000000008', name: 'Água mineral 500 ml', sku: 'BEB-0201', category: SECOS, group: { id: '9b2f1c3a-5d4e-4f60-8a71-0c2d3e4f5a6b', name: 'Geral', is_system: false }, unit: 'un', stock: '48.000', min_stock: '24.000', stock_level: 'ideal', average_cost: '1.4500', stock_value: '69.60', is_active: true, kind: 'raw', correction_factor: '1.00', is_resale: true, last_counted_at: daysAgo(21) },
  { id: '00000000-0000-4000-8000-000000000003', name: 'Leite integral', sku: null, category: SECOS, group: { id: '9b2f1c3a-5d4e-4f60-8a71-0c2d3e4f5a6b', name: 'Geral', is_system: false }, unit: 'l', stock: '8.000', min_stock: '10.000', stock_level: 'low', average_cost: '5.4900', stock_value: '43.92', is_active: true, kind: 'raw', correction_factor: '1.00', is_resale: false, last_counted_at: daysAgo(1) },
  { id: '00000000-0000-4000-8000-000000000004', name: 'Milho em conserva', sku: 'PRD-00124', category: SECOS, group: { id: '9b2f1c3a-5d4e-4f60-8a71-0c2d3e4f5a6b', name: 'Geral', is_system: false }, unit: 'kg', stock: '12.000', min_stock: '5.000', stock_level: 'ideal', average_cost: '10.7500', stock_value: '129.00', is_active: true, kind: 'raw', correction_factor: '1.00', is_resale: false, last_counted_at: daysAgo(0) },
  { id: '00000000-0000-4000-8000-000000000007', name: 'Molho Pomodoro', sku: null, category: SECOS, group: { id: '9b2f1c3a-5d4e-4f60-8a71-0c2d3e4f5a6b', name: 'Geral', is_system: false }, unit: 'kg', stock: '3.000', min_stock: '1.000', stock_level: 'ideal', average_cost: '13.6400', stock_value: '40.92', is_active: true, kind: 'semi_prepared', correction_factor: '1.00', is_resale: false, last_counted_at: null },
  { id: '00000000-0000-4000-8000-000000000005', name: 'Peito de frango', sku: 'PROD-0042', category: CARNES, group: { id: '9b2f1c3a-5d4e-4f60-8a71-0c2d3e4f5a6b', name: 'Geral', is_system: false }, unit: 'g', stock: '45500.000', min_stock: '20000.000', stock_level: 'excess', average_cost: '0.0198', stock_value: '900.90', is_active: true, kind: 'raw', correction_factor: '1.00', is_resale: false, last_counted_at: daysAgo(5) },
  { id: '00000000-0000-4000-8000-000000000006', name: 'Polpa de açaí', sku: null, category: ANTIGA, group: { id: '9b2f1c3a-5d4e-4f60-8a71-0c2d3e4f5a6b', name: 'Geral', is_system: false }, unit: 'un', stock: '6.000', min_stock: '2.000', stock_level: 'ideal', average_cost: null, stock_value: '0.00', is_active: false, kind: 'raw', correction_factor: '1.00', is_resale: false, last_counted_at: null },
]

const GERAL = { id: '9b2f1c3a-5d4e-4f60-8a71-0c2d3e4f5a6b', name: 'Geral', isSystem: false, itemCount: 5 }
const CARNES_GROUP = { id: '5a1e2d3c-4b5a-4c6d-8e7f-1a2b3c4d5e6f', name: 'Carnes e Aves', isSystem: false, itemCount: 42 }
const PRODUCAO = { id: '0c1d2e3f-4a5b-4c6d-8e7f-9a0b1c2d3e4f', name: 'Preparos', isSystem: true, itemCount: 1 }
const GROUPS: GroupFilterOption[] = [GERAL, CARNES_GROUP, PRODUCAO]

function groupDetail(group: GroupFilterOption, categories: { id: string; name: string }[]): GroupDetail {
  return {
    id: group.id,
    name: group.name,
    is_system: group.isSystem,
    counts_in_cmv: true,
    category_count: categories.length,
    item_count: group.itemCount,
    created_at: '2026-12-01T10:00:00Z',
    updated_at: '2026-12-01T10:00:00Z',
    categories: categories.map((category) => ({ ...category, is_active: true, item_count: 0 })),
  }
}

const SUMMARY: ItemsSummary = { total_stock_value: '72480.50', active_items: 482, below_minimum: 12, active_categories: 14 }

/** A query client already holding the data: the story never calls the API. */
function filledClient(role: Role, lastCount: string | null | undefined = undefined, groupIds: string[] = []): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  const isCook = role === 'cook'
  const items = ITEMS.map((item) => (isCook ? { ...item, average_cost: null, stock_value: null } : item))
  const page: Paginated<ItemListEntry> = { data: items, meta: { page: 1, page_size: 20, total_items: 124, total_pages: 7 } }
  const shown = groupIds.length > 0 ? { ...page, data: items.filter((item) => groupIds.includes(item.group.id)) } : page
  client.setQueryData(inventoryKeys.items({ search: '', categoryId: null, groupIds, status: 'all', level: null, resale: null, page: 1 }), shown)
  client.setQueryData(inventoryKeys.summary(groupIds), { ...SUMMARY, total_stock_value: isCook ? null : SUMMARY.total_stock_value })
  client.setQueryData(inventoryKeys.groupFilterOptions, GROUPS)
  client.setQueryData(inventoryKeys.group(GERAL.id), groupDetail(GERAL, [HORTI, SECOS]))
  client.setQueryData(inventoryKeys.group(CARNES_GROUP.id), groupDetail(CARNES_GROUP, [CARNES]))
  client.setQueryData(inventoryKeys.group(PRODUCAO.id), groupDetail(PRODUCAO, []))
  client.setQueryData(inventoryKeys.categoryOptions, [CARNES, HORTI, SECOS].map(({ id, name }) => ({ id, name })))
  // Without an answer the banner stays out (it never shows an error, Inventory 32 D3)
  if (lastCount !== undefined) client.setQueryData(inventoryKeys.countOverview(), { last_complete_count_at: lastCount })
  return client
}

function withSession(role: Role): void {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Rafael Souza', email: 'rafael.souza@seurestaurante.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role, is_owner: false },
  })
}

/**
 * The item names, "Ver detalhes", "Novo Insumo" and "Grupos" link to the other inventory
 * pages: without these routes a page re-rendered after a filter change broke on "No match".
 */
function useInventoryRoutes(groupIds: string[] = []): void {
  const router = useRouter()
  for (const [path, name] of [
    ['/estoque', 'estoque-visao-geral'],
    ['/estoque/grupos', 'estoque-grupos'],
    ['/estoque/insumos/novo', 'estoque-insumo-novo'],
    ['/estoque/insumos/:itemId', 'estoque-insumo'],
    ['/contagem', 'contagem-visao-geral'],
  ] as const) {
    if (!router.hasRoute(name)) router.addRoute({ path, name, component: { render: () => null } })
  }
  // The filters live in the URL: the groups of the story go there, and no group clears a leftover one
  void router.replace({ name: 'estoque-visao-geral', query: groupIds.length > 0 ? { grupo: groupIds } : {} })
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

function screen(role: Role, lastCount: string | null | undefined = undefined, groupIds: string[] = []): Story {
  return {
    decorators: [
      () => {
        withSession(role)
        return {
          components: { BaseTooltipProvider },
          setup: () => useInventoryRoutes(groupIds),
          provide: { [VUE_QUERY_CLIENT]: filledClient(role, lastCount, groupIds) },
          template:
            '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

export const Admin = screen('admin')
export const Cook = screen('cook')


/** The frame I01: the amber banner of the last complete count (Inventory 32). */
export const ContagemHa8Dias = screen('admin', daysAgo(8))
/** Past two weeks: the banner in red. */
export const ContagemHa15Dias = screen('admin', daysAgo(15))
/** No complete count yet. */
export const SemContagem = screen('admin', null)

/** Inventory 49: the groups in the URL (`?grupo=`) cut the list and the cards, which say "Filtrado". */
export const GruposAplicados: Story = screen('admin', undefined, [GERAL.id])
/** A group with no item for the filters (here Carnes e Aves, with only a category): the table's empty state keeps the group filter. */
export const GrupoSemInsumos: Story = screen('admin', undefined, [CARNES_GROUP.id])
