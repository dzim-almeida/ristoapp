import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { useRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import { recipeKeys } from '../constants'
import type { Paginated, RecipeCategory } from '../types'
import RecipeCategoriesView from './RecipeCategoriesView.vue'

const created = '2026-10-21T15:00:00Z'

// The six suggested categories, one of them inactive (fictitious data)
const CATEGORIES: RecipeCategory[] = [
  { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d71', name: 'Entradas', is_active: true, recipe_count: 5, created_at: created, updated_at: created },
  { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d72', name: 'Pratos Principais', is_active: true, recipe_count: 12, created_at: created, updated_at: created },
  { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d73', name: 'Massas', is_active: true, recipe_count: 4, created_at: created, updated_at: created },
  { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d74', name: 'Sobremesas', is_active: true, recipe_count: 6, created_at: created, updated_at: created },
  { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d75', name: 'Bases, Molhos & Caldos', is_active: true, recipe_count: 9, created_at: created, updated_at: created },
  { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d76', name: 'Bebidas', is_active: false, recipe_count: 0, created_at: created, updated_at: created },
]

/** A query client already holding the data: the story never calls the API. */
function filledClient(categories: RecipeCategory[]): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  const page: Paginated<RecipeCategory> = {
    data: categories,
    meta: { page: 1, page_size: 20, total_items: categories.length, total_pages: 1 },
  }
  client.setQueryData(recipeKeys.categories({ search: '', status: null, page: 1 }), page)
  return client
}

/** The page resolves the recipes overview (its "Voltar" button): without the route it breaks on "No match". */
function useRecipesRoutes(): void {
  const router = useRouter()
  for (const [path, name] of [
    ['/fichas-tecnicas', 'fichas-tecnicas-visao-geral'],
    ['/fichas-tecnicas/categorias', 'fichas-tecnicas-categorias'],
  ] as const) {
    if (!router.hasRoute(name)) router.addRoute({ path, name, component: { render: () => null } })
  }
}

const meta = {
  title: 'Recipes/RecipeCategoriesView',
  component: RecipeCategoriesView,
  parameters: {
    layout: 'padded',
    // Menus and dialogs are teleported to <body>
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
} satisfies Meta<typeof RecipeCategoriesView>

export default meta
type Story = StoryObj<typeof meta>

function screen(categories: RecipeCategory[]): Story {
  return {
    decorators: [
      () => ({
        components: { BaseTooltipProvider },
        setup: useRecipesRoutes,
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
