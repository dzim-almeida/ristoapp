import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'

import { inventoryKeys } from '../constants'
import type { Category, GroupCategory, GroupDetail, Paginated } from '../types'
import GroupDetailView from './GroupDetailView.vue'

const GROUP_ID = '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d72'
const created = '2026-10-07T15:00:00Z'
const category = (index: number, name: string, items: number, isActive = true): GroupCategory => ({
  id: `5c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d${String(index).padStart(2, '0')}`,
  name,
  is_active: isActive,
  item_count: items,
})

// Six categories, one inactive (fictitious data)
const CATEGORIES: GroupCategory[] = [
  category(1, 'Aves', 14),
  category(2, 'Bovinos', 18),
  category(3, 'Peixes e frutos do mar', 5),
  category(4, 'Suínos', 4),
  category(5, 'Embutidos', 0),
  category(6, 'Miúdos', 0, false),
]

const detail = (categories: GroupCategory[], overrides: Partial<GroupDetail> = {}): GroupDetail => ({
  id: GROUP_ID,
  name: 'Carnes e Aves',
  is_system: false,
  counts_in_cmv: true,
  category_count: categories.length,
  item_count: categories.reduce((total, current) => total + current.item_count, 0),
  created_at: created,
  updated_at: created,
  categories,
  ...overrides,
})

// "Vincular existente": categories outside this group, one inactive
const LINKABLE: Category[] = [
  { id: '3fa85f64-5717-4562-b3fc-2c963f66afa1', name: 'Frios e Embutidos', is_active: true, item_count: 7, created_at: created, updated_at: created },
  { id: '3fa85f64-5717-4562-b3fc-2c963f66afa2', name: 'Laticínios', is_active: true, item_count: 1, created_at: created, updated_at: created },
  { id: '3fa85f64-5717-4562-b3fc-2c963f66afa3', name: 'Descartáveis', is_active: false, item_count: 0, created_at: created, updated_at: created },
]

/** A query client already holding the data: the story never calls the API. */
function filledClient(group: GroupDetail): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  client.setQueryData(inventoryKeys.group(GROUP_ID), group)
  const page: Paginated<Category> = { data: LINKABLE, meta: { page: 1, page_size: 100, total_items: LINKABLE.length, total_pages: 1 } }
  client.setQueryData(inventoryKeys.linkableCategories(''), page)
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

/** "Voltar para Grupos" and the items shortcuts need their routes. */
function useGroupRoutes(): void {
  const router = useRouter()
  for (const [path, name] of [
    ['/estoque', 'estoque-visao-geral'],
    ['/estoque/grupos', 'estoque-grupos'],
  ] as const) {
    if (!router.hasRoute(name)) router.addRoute({ path, name, component: { render: () => null } })
  }
}

const meta = {
  title: 'Inventory/GroupDetailView',
  component: GroupDetailView,
  args: { groupId: GROUP_ID },
  parameters: {
    layout: 'padded',
    // Menus and dialogs are teleported to <body>
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
} satisfies Meta<typeof GroupDetailView>

export default meta
type Story = StoryObj<typeof meta>

function screen(role: Role, group: GroupDetail): Story {
  return {
    decorators: [
      () => {
        withSession(role)
        return {
          components: { BaseTooltipProvider },
          setup: useGroupRoutes,
          provide: { [VUE_QUERY_CLIENT]: filledClient(group) },
          template:
            '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

export const Admin = screen('admin', detail(CATEGORIES))
export const NoCategories = screen('admin', detail([]))
/** 15 of 15: yellow counter, "Adicionar Categoria" disabled and the notice. */
export const LimitReached = screen(
  'admin',
  detail(Array.from({ length: 15 }, (_, index) => category(index + 1, `Categoria ${index + 1}`, index % 3))),
)
/** The system group: info notice, no buttons and no menus. */
export const Production = screen(
  'admin',
  detail([category(1, 'Molhos', 3), category(2, 'Massas frescas', 2)], { name: 'Preparos', is_system: true }),
)
/** Stockist and cook: no counter, no buttons and no "Ações" column. */
export const ReadOnly = screen('cook', detail(CATEGORIES))

async function openAddCategory(canvasElement: HTMLElement): Promise<void> {
  const add = [...canvasElement.querySelectorAll('button')].find((button) => button.textContent?.trim() === 'Adicionar Categoria')
  add?.click()
}

export const AddCategoryCreate: Story = {
  ...screen('admin', detail(CATEGORIES)),
  play: async ({ canvasElement }) => openAddCategory(canvasElement),
}

export const AddCategoryLink: Story = {
  ...screen('admin', detail(CATEGORIES)),
  play: async ({ canvasElement }) => {
    await openAddCategory(canvasElement)
    await new Promise((resolve) => setTimeout(resolve, 100))
    const tab = [...document.querySelectorAll<HTMLElement>('[role="radio"]')].find((radio) => radio.textContent?.includes('Vincular existente'))
    tab?.click()
  },
}
