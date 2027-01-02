import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { ApiError } from '@/shared/api/errors'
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
  consolidated_cost: null,
  yield_quantity: '1.000',
  yield_unit: 'un',
  cost_per_unit: null,
  shelf_lives: null,
  ...fields,
})

// The rows of the Figma (398:1657) and an inactive dish (fictitious data)
const RECIPES: RecipeListItem[] = [
  row(1, { name: 'Filé Mignon ao Poivre Vert', cost_per_portion: '26.80', menu_price: '89.00', cmv_percent: '30.1', health: 'balanced' }),
  row(4, { name: 'Risoto de Cogumelos Trufados', cost_per_portion: '14.20', menu_price: '68.00', cmv_percent: '20.9', health: 'profitable' }),
  row(2, { name: 'Carpaccio Trufado Clássico', category: ENTRADAS, cost_per_portion: '18.50', menu_price: '52.00', cmv_percent: '35.6', health: 'alert' }),
  row(8, { name: 'Petit Gâteau de Chocolate Belga', category: SOBREMESAS, cost_per_portion: '8.90', menu_price: '34.00', cmv_percent: '26.2', health: 'profitable' }),
  row(5, { name: 'Tagliolini com Frutos do Mar', category: MASSAS, cost_per_portion: '29.40', menu_price: '94.00', cmv_percent: '31.3', health: 'balanced' }),
  row(9, { name: 'Lasanha à Bolonhesa', category: MASSAS, is_active: false, cost_per_portion: '21.00', menu_price: '72.00', cmv_percent: '29.2', health: 'balanced' }),
]

/** A dish with an ingredient without cost: no CMV %, no health (review R1). */
const INCOMPLETE = row(3, { name: 'Bacalhau à Brás', cost_per_portion: '12.40', menu_price: '78.00', missing_cost: true })

const COUNTS = { final_dish: 38, sub_recipe: 12 }
const DISH_SUMMARY: RecipesSummary = {
  total_recipes: 38,
  average_cmv_percent: '28.4',
  average_profit: '41.20',
  without_shelf_life: null,
  incomplete_cost: 0,
  counts: COUNTS,
}
const PRODUCTION_SUMMARY: RecipesSummary = {
  total_recipes: 12,
  average_cmv_percent: null,
  average_profit: null,
  without_shelf_life: 3,
  incomplete_cost: 0,
  counts: COUNTS,
}
const EMPTY_SUMMARY: RecipesSummary = {
  total_recipes: 0,
  average_cmv_percent: null,
  average_profit: null,
  without_shelf_life: null,
  incomplete_cost: 0,
  counts: { final_dish: 0, sub_recipe: 0 },
}

const DISHES = RECIPES
const days = (name: string, value: number) => ({ name, shelf_life: { value, unit: 'days' as const, hours: value * 24 } })
const PREPARATIONS: RecipeListItem[] = [
  row(3, {
    name: 'Molho Pomodoro',
    recipe_type: 'sub_recipe',
    category: BASES,
    cost_per_portion: '1.36',
    has_shelf_life: true,
    consolidated_cost: '35.50',
    yield_quantity: '2.500',
    yield_unit: 'kg',
    cost_per_unit: '14.2000',
    shelf_lives: [days('Refrigerado', 3), days('Congelado', 30)],
  }),
  row(6, {
    name: 'Caldo de Legumes',
    recipe_type: 'sub_recipe',
    category: BASES,
    cost_per_portion: '0.84',
    has_shelf_life: true,
    consolidated_cost: '12.60',
    yield_quantity: '4.000',
    yield_unit: 'l',
    cost_per_unit: '3.1500',
    shelf_lives: [days('Refrigerado', 5)],
    missing_cost: true,
  }),
  row(7, {
    name: 'Massa Fresca',
    recipe_type: 'sub_recipe',
    category: MASSAS,
    cost_per_portion: '2.10',
    has_shelf_life: false,
    consolidated_cost: '21.00',
    yield_quantity: '10.000',
    yield_unit: 'un',
    cost_per_unit: '2.1000',
    shelf_lives: [],
  }),
]

interface Scenario {
  role: Role
  /** The tab: Pratos by default. */
  tab?: 'final_dish' | 'sub_recipe'
  /** The company has no recipe of the type. */
  empty?: boolean
  /** The category filter of the URL (Figma 2042:2354). */
  categoryId?: string
  /** Some dish has an ingredient without cost. */
  incomplete?: boolean
  /** The list failed to load. */
  failed?: boolean
}

/** A query client already holding the data: the story never calls the API. */
function filledClient({ role, tab = 'final_dish', empty = false, categoryId, incomplete = false, failed = false }: Scenario): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false, retryOnMount: false } } })
  const isCook = role === 'cook'
  const source = tab === 'final_dish' ? (incomplete ? [INCOMPLETE, ...DISHES] : DISHES) : PREPARATIONS
  const rows = (empty ? [] : categoryId ? source.filter((recipe) => recipe.category.id === categoryId) : source).map((recipe) =>
    isCook ? { ...recipe, cost_per_portion: null, consolidated_cost: null, cost_per_unit: null, menu_price: null, cmv_percent: null, health: null } : recipe,
  )
  const total = empty ? 0 : categoryId ? rows.length : tab === 'final_dish' ? 38 : 12
  const page: Paginated<RecipeListItem> = { data: rows, meta: { page: 1, page_size: 20, total_items: total, total_pages: Math.ceil(total / 20) } }
  const listKey = recipeKeys.list({ search: '', categoryId: categoryId ?? null, type: tab, status: null, health: null, page: 1 })
  if (failed) {
    const error = new ApiError(0, 'NETWORK_ERROR', 'Sem conexão com o servidor. Verifique a internet.')
    client.getQueryCache().build(client, { queryKey: listKey }).setState({ status: 'error', error, fetchStatus: 'idle' })
  } else {
    client.setQueryData(listKey, page)
  }
  const base = empty ? EMPTY_SUMMARY : tab === 'final_dish' ? DISH_SUMMARY : PRODUCTION_SUMMARY
  const summary = incomplete || tab === 'sub_recipe' ? { ...base, incomplete_cost: empty ? 0 : 1 } : base
  client.setQueryData(recipeKeys.summary(tab), isCook ? { ...summary, average_cmv_percent: null, average_profit: null, incomplete_cost: null } : summary)
  const options = (categories: { id: string; name: string }[]) => categories.map(({ id, name }) => ({ id, name }))
  client.setQueryData([...recipeKeys.categoryOptions, 'dish'], options([ENTRADAS, MASSAS, PRATOS, SOBREMESAS]))
  client.setQueryData([...recipeKeys.categoryOptions, 'production'], options([BASES, MASSAS]))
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

/** The recipe names, the menu and the header buttons link to the other recipe pages. */
function useRecipesRoutes(): void {
  const router = useRouter()
  for (const [path, name] of [
    ['/fichas-tecnicas', 'fichas-tecnicas-visao-geral'],
    ['/fichas-tecnicas/categorias', 'fichas-tecnicas-categorias'],
    ['/fichas-tecnicas/modos-conservacao', 'fichas-tecnicas-modos-conservacao'],
    ['/fichas-tecnicas/importar', 'fichas-tecnicas-importar'],
    ['/fichas-tecnicas/nova', 'ficha-tecnica-nova'],
    ['/fichas-tecnicas/:recipeId', 'ficha-tecnica'],
  ] as const) {
    if (!router.hasRoute(name)) router.addRoute({ path, name, component: { render: () => null } })
  }
}

const PHONE = { name: 'Celular 390 × 844', styles: { width: '390px', height: '844px' }, type: 'mobile' as const }

const meta = {
  title: 'Recipes/RecipesView',
  component: RecipesView,
  parameters: {
    layout: 'padded',
    viewport: { options: { phone: PHONE } },
    // Menus and dialogs are teleported to <body>
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
} satisfies Meta<typeof RecipesView>

export default meta
type Story = StoryObj<typeof meta>

function screen(scenario: Scenario): Story {
  return {
    decorators: [
      () => {
        withSession(scenario.role)
        return {
          components: { BaseTooltipProvider },
          setup() {
            useRecipesRoutes()
            // Storybook cannot set the first URL: the tab and the filter go through the router
            const query: Record<string, string> = {}
            if (scenario.tab === 'sub_recipe') query.tipo = 'sub-receita'
            if (scenario.categoryId) query.categoria = scenario.categoryId
            void useRouter().replace({ query })
          },
          provide: { [VUE_QUERY_CLIENT]: filledClient(scenario) },
          template:
            '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

export const Admin = screen({ role: 'admin' })
export const Stockist = screen({ role: 'stockist' })
export const Cook = screen({ role: 'cook' })
/** The production tab: "Total de preparos", "Sem validade", cost, yield and shelf life (Tech-spec 36 §6.1). */
export const Production = screen({ role: 'admin', tab: 'sub_recipe' })
export const ProductionCook = screen({ role: 'cook', tab: 'sub_recipe' })
export const DishesEmpty = screen({ role: 'admin', empty: true })
export const ProductionEmpty = screen({ role: 'admin', tab: 'sub_recipe', empty: true })
/** Only the categories of the group of the tab, and the filter applied (Figma 2042:2354). */
export const CategoryFilter = screen({ role: 'admin', categoryId: MASSAS.id })
/** An ingredient without cost: "—" in the CMV %, its own badge and the note in the averages. */
export const IncompleteCost = screen({ role: 'admin', incomplete: true })
/** Below 640 px the rows are cards. */
export const PhoneCards: Story = { ...screen({ role: 'admin' }), globals: { viewport: { value: 'phone', isRotated: false } } }
export const LoadError = screen({ role: 'admin', failed: true })
