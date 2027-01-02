import { VUE_QUERY_CLIENT, QueryClient } from '@tanstack/vue-query'
import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'

import { recipeKeys } from '../constants'
import type { FinalDishFinancials, Paginated, Recipe, RecipeHistoryEntry } from '../types'
import RecipeDetailView from './RecipeDetailView.vue'

const PRATOS = { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d71', name: 'Pratos Principais', is_active: true }
const RECIPE_ID = '11111111-1111-4111-8111-111111111111'

const line = (index: number, name: string, fields: { gross: string; net: string; factor: string; unit?: 'kg' | 'l'; cost: string }) => ({
  id: `2222222${index}-2222-4222-8222-222222222222`,
  position: index,
  inventory_item: {
    id: `3333333${index}-3333-4333-8333-333333333333`,
    name,
    kind: 'raw' as const,
    unit: fields.unit ?? ('kg' as const),
    is_active: true,
    stock_level: index === 1 ? ('critical' as const) : ('ideal' as const),
    sub_recipe_id: null,
  },
  unit: fields.unit ?? ('kg' as const),
  gross_quantity: fields.gross,
  net_quantity: fields.net,
  correction_factor: fields.factor,
  cost: fields.cost,
  missing_cost: false,
})

const DISH_FINANCIALS: FinalDishFinancials = {
  ingredients_cost: '7.73',
  cost_per_portion: '7.73',
  labor_cost: '3.50',
  additional_costs: '1.80',
  other_fees: '1.20',
  consolidated_cost: '14.23',
  consolidated_cost_per_portion: '14.23',
  markup: '2.80',
  suggested_price: '39.84',
  menu_price: '42.00',
  profit: '27.77',
  margin_percent: '66.1',
  margin_band: 'target',
  cmv_percent: '18.4',
  health: 'profitable',
}

// The risotto of the Figma (398:493), fictitious data
const RECIPE: Recipe = {
  id: RECIPE_ID,
  code: 'REC-004',
  recipe_type: 'final_dish',
  name: 'Risoto de Cogumelos Trufado',
  category: PRATOS,
  is_active: true,
  serving_container: 'Bowl Porcelana 500ml',
  description: null,
  yield_quantity: '0.350',
  yield_unit: 'kg',
  portions: 1,
  prep_time_minutes: 35,
  inventory_item: null,
  items: [
    line(1, 'Arroz Arbóreo Tipo 00', { gross: '0.120', net: '0.120', factor: '1.0000', cost: '1.48' }),
    line(2, 'Mix de Cogumelos', { gross: '0.080', net: '0.070', factor: '1.1429', cost: '4.20' }),
    line(3, 'Manteiga Sem Sal Extra', { gross: '0.020', net: '0.020', factor: '1.0000', cost: '0.90' }),
    line(4, 'Vinho Branco Seco', { gross: '0.050', net: '0.050', factor: '1.0000', unit: 'l', cost: '1.15' }),
  ],
  steps: [{ position: 1, text: 'Em uma panela de fundo grosso, aqueça o azeite e refogue a cebola até ficar translúcida.' }],
  shelf_lives: [],
  missing_cost: false,
  financials: DISH_FINANCIALS,
  created_at: '2026-10-22T15:00:00Z',
  updated_at: '2026-10-22T15:00:00Z',
}

// The suggested modes (production decision 52)
// The Molho Pomodoro of the Figma (401:2189), fictitious data
const SUB_RECIPE: Recipe = {
  ...RECIPE,
  code: 'REC-007',
  recipe_type: 'sub_recipe',
  name: 'Molho Pomodoro Rústico Base',
  category: { id: PRATOS.id, name: 'Bases, Molhos & Caldos', is_active: true },
  serving_container: null,
  yield_quantity: '2.500',
  portions: 10,
  inventory_item: { id: '44444444-4444-4444-8444-444444444444', unit: 'kg', is_active: true },
  shelf_lives: [
    {
      conservation_mode_id: '0b8f2c1e-4d5a-4b6c-8d7e-9f0a1b2c3d41',
      name: 'Refrigerado',
      temperature_range: 'até 4 °C',
      is_active: true,
      shelf_life: { value: 3, unit: 'days', hours: 72 },
      max_shelf_life: { value: 5, unit: 'days', hours: 120 },
    },
    {
      conservation_mode_id: '0b8f2c1e-4d5a-4b6c-8d7e-9f0a1b2c3d42',
      name: 'Congelado',
      temperature_range: '−18 °C ou menos',
      is_active: true,
      shelf_life: { value: 30, unit: 'days', hours: 720 },
      max_shelf_life: null,
    },
  ],
  items: [
    line(1, 'Tomate Pelati Italiano', { gross: '2.000', net: '1.900', factor: '1.0526', cost: '16.80' }),
    line(2, 'Cebola Roxa Picada', { gross: '0.350', net: '0.300', factor: '1.1667', cost: '2.10' }),
    line(3, 'Azeite de Oliva Extra Virgem', { gross: '0.100', net: '0.100', factor: '1.0000', unit: 'l', cost: '5.80' }),
    line(4, 'Alho Triturado Fresco', { gross: '0.040', net: '0.040', factor: '1.0000', cost: '1.20' }),
  ],
  financials: {
    ingredients_cost: '25.90',
    cost_per_portion: '2.59',
    ingredients_cost_per_unit: '10.3600',
    labor_cost: '5.00',
    losses_cost: '0.00',
    consolidated_cost: '30.90',
    cost_per_unit: '12.3600',
    cost_per_dose: '3.09',
  },
}

const entry = (index: number, action: string, changes: RecipeHistoryEntry['changes']): RecipeHistoryEntry => ({
  id: `5555555${index}-5555-4555-8555-555555555555`,
  actor_name: index % 2 ? 'Rafael Souza' : 'Ana Lima',
  action,
  changes,
  created_at: `2027-01-0${9 - index}T14:30:00Z`,
})
const amount = (name: string, gross: string, net: string) => ({ name, unit: 'g', gross, net })
const HISTORY: Paginated<RecipeHistoryEntry> = {
  data: [
    entry(1, 'update', {
      menu_price: { from: '40.00', to: '42.00' },
      items: {
        added: [amount('Parmesão', '25.000', '25.000')],
        removed: [amount('Salsa', '5.000', '5.000')],
        changed: [{ name: 'Mix de Cogumelos', from: amount('Mix de Cogumelos', '70.000', '60.000'), to: amount('Mix de Cogumelos', '80.000', '70.000') }],
      },
      steps: { from: 1, to: 1 },
    }),
    entry(2, 'reactivate', null),
    entry(3, 'create', null),
  ],
  meta: { page: 1, page_size: 10, total_items: 3, total_pages: 1 },
}
const NO_HISTORY: Paginated<RecipeHistoryEntry> = { data: [], meta: { page: 1, page_size: 10, total_items: 0, total_pages: 0 } }

/** A query client already holding the data: the story never calls the API on mount. */
function filledClient(recipe: Recipe, history: Paginated<RecipeHistoryEntry>): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  client.setQueryData(recipeKeys.recipe(RECIPE_ID), recipe)
  client.setQueryData(recipeKeys.history(RECIPE_ID, 1), history)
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

/** The links resolve these names: without the routes they break on "No match". */
function useRecipesRoutes(): void {
  const router = useRouter()
  for (const [path, name] of [
    ['/fichas-tecnicas', 'fichas-tecnicas-visao-geral'],
    ['/fichas-tecnicas/nova', 'ficha-tecnica-nova'],
    ['/fichas-tecnicas/:recipeId', 'ficha-tecnica'],
    ['/fichas-tecnicas/:recipeId/editar', 'ficha-tecnica-editar'],
    ['/estoque/insumos/:itemId', 'estoque-insumo'],
  ] as const) {
    if (!router.hasRoute(name)) router.addRoute({ path, name, component: { render: () => null } })
  }
}

const meta = {
  title: 'Recipes/RecipeDetailView',
  component: RecipeDetailView,
  parameters: {
    layout: 'padded',
    // Menus and dialogs are teleported to <body>
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
} satisfies Meta<typeof RecipeDetailView>

export default meta
type Story = StoryObj<typeof meta>

function screen(role: Role, recipe: Recipe, history = HISTORY): Story {
  return {
    args: { recipeId: RECIPE_ID },
    decorators: [
      () => {
        withSession(role)
        return {
          components: { BaseTooltipProvider },
          setup: useRecipesRoutes,
          provide: { [VUE_QUERY_CLIENT]: filledClient(recipe, history) },
          template:
            '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background p-4 sm:p-8"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

export const Dish = screen('admin', { ...RECIPE, description: 'Risoto cremoso, finalizado com azeite trufado.' })
export const Preparation = screen('admin', SUB_RECIPE, NO_HISTORY)
/** An ingredient without cost: no health, no price and no margin (review R1). */
export const IncompleteCost = screen('admin', {
  ...RECIPE,
  missing_cost: true,
  items: RECIPE.items.map((item, index) => (index === 1 ? { ...item, cost: '0.00', missing_cost: true } : item)),
  financials: {
    ...DISH_FINANCIALS,
    ingredients_cost: '3.53',
    cost_per_portion: '3.53',
    other_fees: '0.00',
    consolidated_cost: '8.83',
    consolidated_cost_per_portion: '8.83',
    suggested_price: null,
    profit: null,
    margin_percent: null,
    margin_band: null,
    cmv_percent: null,
    health: null,
  },
})
/** The stockist does everything but delete. */
export const Inactive = screen('stockist', { ...RECIPE, is_active: false })

/** The cook's answer has no cost nor stock level (count decision 137, Tech-spec 19). */
const forCook = (recipe: Recipe): Recipe => ({
  ...recipe,
  financials: null,
  items: recipe.items.map(({ inventory_item: { stock_level: _level, ...item }, ...rest }) => ({ ...rest, inventory_item: item, cost: null })),
})
export const Cook = screen('cook', forCook(RECIPE))
export const PreparationCook = screen('cook', forCook(SUB_RECIPE))
