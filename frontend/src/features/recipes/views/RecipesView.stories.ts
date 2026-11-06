import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'

import { recipeKeys } from '../constants'
import type { Paginated, RecipeListItem, RecipesSummary } from '../types'
import RecipesView from './RecipesView.vue'

const PRATOS = { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d71', name: 'Pratos Principais', is_active: true }
const ENTRADAS = { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d72', name: 'Entradas', is_active: true }
const SOBREMESAS = { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d73', name: 'Sobremesas', is_active: true }
const MASSAS = { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d74', name: 'Massas', is_active: true }
const BASES = { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d75', name: 'Bases, Molhos & Caldos', is_active: true }

const row = (index: number, fields: Partial<RecipeListItem>): RecipeListItem => ({
  id: `00000000-0000-4000-8000-00000000000${index}`,
  code: `REC-00${index}`,
  name: '',
  recipe_type: 'final_dish',
  category: PRATOS,
  is_active: true,
  cost_per_portion: null,
  menu_price: null,
  cmv_percent: null,
  health: null,
  missing_cost: false,
  has_shelf_life: null,
  ...fields,
})

// The rows of the Figma (398:1657), a sub-recipe and an inactive recipe (fictitious data)
const RECIPES: RecipeListItem[] = [
  row(1, { name: 'Filé Mignon ao Poivre Vert', cost_per_portion: '26.80', menu_price: '89.00', cmv_percent: '30.1', health: 'balanced' }),
  row(4, { name: 'Risoto de Cogumelos Trufados', cost_per_portion: '14.20', menu_price: '68.00', cmv_percent: '20.9', health: 'profitable' }),
  row(2, { name: 'Carpaccio Trufado Clássico', category: ENTRADAS, cost_per_portion: '18.50', menu_price: '52.00', cmv_percent: '35.6', health: 'alert' }),
  row(8, { name: 'Petit Gâteau de Chocolate Belga', category: SOBREMESAS, cost_per_portion: '8.90', menu_price: '34.00', cmv_percent: '26.2', health: 'profitable', missing_cost: true }),
  row(5, { name: 'Tagliolini com Frutos do Mar', category: MASSAS, cost_per_portion: '29.40', menu_price: '94.00', cmv_percent: '31.3', health: 'balanced' }),
  row(3, { name: 'Molho Pomodoro', recipe_type: 'sub_recipe', category: BASES, cost_per_portion: '1.36' }),
  row(9, { name: 'Lasanha à Bolonhesa', category: MASSAS, is_active: false, cost_per_portion: '21.00', menu_price: '72.00', cmv_percent: '29.2', health: 'balanced' }),
]

const SUMMARY: RecipesSummary = { total_recipes: 38, average_cmv_percent: '28.4', average_profit: '41.20' }

/** A query client already holding the data: the story never calls the API. */
function filledClient(role: Role): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  const isCook = role === 'cook'
  const recipes = RECIPES.map((recipe) =>
    isCook ? { ...recipe, cost_per_portion: null, menu_price: null, cmv_percent: null, health: null } : recipe,
  )
  const page: Paginated<RecipeListItem> = { data: recipes, meta: { page: 1, page_size: 20, total_items: 38, total_pages: 2 } }
  client.setQueryData(recipeKeys.list({ search: '', categoryId: null, type: null, status: null, health: null, page: 1 }), page)
  client.setQueryData(recipeKeys.summary, isCook ? { ...SUMMARY, average_cmv_percent: null, average_profit: null } : SUMMARY)
  client.setQueryData(recipeKeys.categoryOptions, [BASES, ENTRADAS, MASSAS, PRATOS, SOBREMESAS].map(({ id, name }) => ({ id, name })))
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

/** The recipe names, the menu and the header buttons link to the other recipe pages. */
function useRecipesRoutes(): void {
  const router = useRouter()
  for (const [path, name] of [
    ['/fichas-tecnicas', 'fichas-tecnicas-visao-geral'],
    ['/fichas-tecnicas/categorias', 'fichas-tecnicas-categorias'],
    ['/fichas-tecnicas/nova', 'ficha-tecnica-nova'],
    ['/fichas-tecnicas/:recipeId', 'ficha-tecnica'],
  ] as const) {
    if (!router.hasRoute(name)) router.addRoute({ path, name, component: { render: () => null } })
  }
}

const meta = {
  title: 'Recipes/RecipesView',
  component: RecipesView,
  parameters: {
    layout: 'padded',
    // Menus and dialogs are teleported to <body>
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
} satisfies Meta<typeof RecipesView>

export default meta
type Story = StoryObj<typeof meta>

function screen(role: Role): Story {
  return {
    decorators: [
      () => {
        withSession(role)
        return {
          components: { BaseTooltipProvider },
          setup: useRecipesRoutes,
          provide: { [VUE_QUERY_CLIENT]: filledClient(role) },
          template:
            '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

export const Admin = screen('admin')
export const Stockist = screen('stockist')
export const Cook = screen('cook')
