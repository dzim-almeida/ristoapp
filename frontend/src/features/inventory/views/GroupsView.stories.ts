import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'

import { inventoryKeys } from '../constants'
import type { Group, GroupOption, Paginated } from '../types'
import GroupsView from './GroupsView.vue'

const created = '2026-10-07T15:00:00Z'
const group = (index: number, name: string, categories: number, items: number, isSystem = false): Group => ({
  id: `7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7${index}`,
  name,
  is_system: isSystem,
  counts_in_cmv: true,
  category_count: categories,
  item_count: items,
  created_at: created,
  updated_at: created,
})

// Six groups, one of them the system one (fictitious data)
const GROUPS: Group[] = [
  group(1, 'Bebidas', 3, 19),
  group(2, 'Carnes e Aves', 6, 41),
  { ...group(3, 'Hortifrúti', 4, 27), counts_in_cmv: false },
  group(4, 'Laticínios e Frios', 2, 0),
  group(5, 'Secos e grãos para a cozinha quente', 5, 33),
  group(6, 'Preparos', 4, 12, true),
]

const optionsOf = (count: number): GroupOption[] =>
  Array.from({ length: count }, (_, index) => ({ id: `1c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d${String(index).padStart(2, '0')}`, name: `Grupo ${index + 1}`, is_system: false }))

/** A query client already holding the data: the story never calls the API. */
function filledClient(groups: Group[], optionCount: number): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  const page: Paginated<Group> = { data: groups, meta: { page: 1, page_size: 20, total_items: groups.length, total_pages: 1 } }
  client.setQueryData(inventoryKeys.groups({ search: '', page: 1, cmv: 'all' }), page)
  client.setQueryData(inventoryKeys.groupOptions, optionsOf(optionCount))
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

/** The rows link to the group detail: without the route a re-render broke on "No match". */
function useGroupRoutes(): void {
  const router = useRouter()
  for (const [path, name] of [
    ['/estoque', 'estoque-visao-geral'],
    ['/estoque/grupos/:groupId', 'estoque-grupo'],
  ] as const) {
    if (!router.hasRoute(name)) router.addRoute({ path, name, component: { render: () => null } })
  }
}

const meta = {
  title: 'Inventory/GroupsView',
  component: GroupsView,
  parameters: {
    layout: 'padded',
    // Menus and dialogs are teleported to <body>
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
} satisfies Meta<typeof GroupsView>

export default meta
type Story = StoryObj<typeof meta>

function screen(role: Role, groups: Group[], optionCount: number): Story {
  return {
    decorators: [
      () => {
        withSession(role)
        return {
          components: { BaseTooltipProvider },
          setup: useGroupRoutes,
          provide: { [VUE_QUERY_CLIENT]: filledClient(groups, optionCount) },
          template:
            '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

export const Admin = screen('admin', GROUPS, 6)
/** 10 of 10: yellow counter, "Novo Grupo" disabled and the notice. */
export const LimitReached = screen('admin', GROUPS, 10)
export const Empty = screen('admin', [], 0)
/** Stockist and cook: no counter, no "Novo Grupo" and no "Ações" column. */
export const ReadOnly = screen('stockist', GROUPS, 6)
export const DialogOpen: Story = {
  ...screen('admin', GROUPS, 6),
  play: async ({ canvasElement }) => {
    const create = [...canvasElement.querySelectorAll('button')].find((button) => button.textContent?.trim() === 'Novo Grupo')
    create?.click()
  },
}
