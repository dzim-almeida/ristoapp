import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'

import { BaseTooltipProvider } from '@/shared/components'

import { inventoryKeys } from '../constants'
import type { Category, Paginated } from '../types'
import CategoriesView from './CategoriesView.vue'

const created = '2026-10-07T15:00:00Z'

// The six suggested categories, one inactive and one with a long name (fictitious data)
const CATEGORIES: Category[] = [
  { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d71', name: 'Bebidas', is_active: true, item_count: 12, created_at: created, updated_at: created },
  { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d72', name: 'Carnes', is_active: true, item_count: 8, created_at: created, updated_at: created },
  { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d73', name: 'Hortifrúti', is_active: true, item_count: 21, created_at: created, updated_at: created },
  { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d74', name: 'Laticínios', is_active: true, item_count: 6, created_at: created, updated_at: created },
  { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d75', name: 'Secos e grãos para a cozinha quente', is_active: true, item_count: 0, created_at: created, updated_at: created },
  { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d76', name: 'Descartáveis', is_active: false, item_count: 0, created_at: created, updated_at: created },
]

/** A query client already holding the data: the story never calls the API. */
function filledClient(categories: Category[]): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  const page: Paginated<Category> = {
    data: categories,
    meta: { page: 1, page_size: 20, total_items: categories.length, total_pages: 1 },
  }
  client.setQueryData(inventoryKeys.categories({ search: '', status: null, page: 1 }), page)
  return client
}

const meta = {
  title: 'Inventory/CategoriesView',
  component: CategoriesView,
  parameters: {
    layout: 'padded',
    // Menus and dialogs are teleported to <body>
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
} satisfies Meta<typeof CategoriesView>

export default meta
type Story = StoryObj<typeof meta>

function screen(categories: Category[]): Story {
  return {
    decorators: [
      () => ({
        components: { BaseTooltipProvider },
        provide: { [VUE_QUERY_CLIENT]: filledClient(categories) },
        template: '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
      }),
    ],
  }
}

export const Full = screen(CATEGORIES)
export const Empty = screen([])
export const DialogOpen: Story = {
  ...screen(CATEGORIES),
  play: async ({ canvasElement }) => {
    const create = [...canvasElement.querySelectorAll('button')].find((button) => button.textContent?.trim() === 'Nova Categoria')
    create?.click()
  },
}
