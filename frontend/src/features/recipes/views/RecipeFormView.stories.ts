import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'

import { recipeKeys } from '../constants'
import { recipesService } from '../service'
import type { ConservationModeOption, FinalDishFinancials, Recipe, SingleDishPreview } from '../types'
import RecipeFormView from './RecipeFormView.vue'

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
const MODES: ConservationModeOption[] = [
  {
    id: '0b8f2c1e-4d5a-4b6c-8d7e-9f0a1b2c3d41',
    name: 'Refrigerado',
    temperature_range: 'até 4 °C',
    default_shelf_life: { value: 3, unit: 'days', hours: 72 },
    max_shelf_life: { value: 5, unit: 'days', hours: 120 },
  },
  {
    id: '0b8f2c1e-4d5a-4b6c-8d7e-9f0a1b2c3d42',
    name: 'Congelado',
    temperature_range: '−18 °C ou menos',
    default_shelf_life: { value: 30, unit: 'days', hours: 720 },
    max_shelf_life: null,
  },
  {
    id: '0b8f2c1e-4d5a-4b6c-8d7e-9f0a1b2c3d43',
    name: 'Quente',
    temperature_range: 'acima de 60 °C',
    default_shelf_life: { value: 4, unit: 'hours', hours: 4 },
    max_shelf_life: { value: 6, unit: 'hours', hours: 6 },
  },
]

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
      conservation_mode_id: MODES[0]!.id,
      name: 'Refrigerado',
      temperature_range: 'até 4 °C',
      is_active: true,
      shelf_life: { value: 3, unit: 'days', hours: 72 },
      max_shelf_life: { value: 5, unit: 'days', hours: 120 },
    },
    {
      conservation_mode_id: MODES[1]!.id,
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

/** A query client already holding the data: the story never calls the API on mount. */
function filledClient(recipe: Recipe): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  client.setQueryData(recipeKeys.recipe(RECIPE_ID), recipe)
  const group = recipe.recipe_type === 'final_dish' ? 'dish' : 'production'
  client.setQueryData([...recipeKeys.categoryOptions, group], [{ id: recipe.category.id, name: recipe.category.name }])
  client.setQueryData(recipeKeys.servingContainers, ['Bowl Porcelana 500ml', 'Prato raso 28 cm'])
  client.setQueryData(recipeKeys.conservationModeOptions, MODES)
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

/** The back button resolves the dashboard: without the routes it breaks on "No match". */
function useRecipesRoutes(): void {
  const router = useRouter()
  for (const [path, name] of [
    ['/fichas-tecnicas', 'fichas-tecnicas-visao-geral'],
    ['/fichas-tecnicas/nova', 'ficha-tecnica-nova'],
    ['/fichas-tecnicas/modos-conservacao', 'fichas-tecnicas-modos-conservacao'],
    ['/fichas-tecnicas/:recipeId', 'ficha-tecnica'],
    ['/fichas-tecnicas/:recipeId/editar', 'ficha-tecnica-editar'],
  ] as const) {
    if (!router.hasRoute(name)) router.addRoute({ path, name, component: { render: () => null } })
  }
  if (!router.hasRoute('estoque-insumo')) {
    router.addRoute({ path: '/estoque/insumos/:itemId', name: 'estoque-insumo', component: { render: () => null } })
  }
}

const meta = {
  title: 'Recipes/RecipeFormView',
  component: RecipeFormView,
  parameters: {
    layout: 'padded',
    // Menus and dialogs are teleported to <body>
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
} satisfies Meta<typeof RecipeFormView>

export default meta
type Story = StoryObj<typeof meta>

function screen(role: Role, recipeId: string | undefined, recipe: Recipe = RECIPE): Story {
  return {
    args: { recipeId },
    decorators: [
      () => {
        withSession(role)
        return {
          components: { BaseTooltipProvider },
          setup: useRecipesRoutes,
          provide: { [VUE_QUERY_CLIENT]: filledClient(recipe) },
          template:
            '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

export const NewFinalDish = screen('admin', undefined)
/** An old recipe: "Outros valores" is a part of the total (Tech-spec 37 §6.1). */
export const Edition = screen('admin', RECIPE_ID)
/** An ingredient without cost: the alert names it and no result is shown (review R1). */
export const IncompleteCost = screen('admin', RECIPE_ID, {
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
/** CMV and margin disagree: a sentence says why (review R7). */
export const OppositeBands = screen('admin', RECIPE_ID, {
  ...RECIPE,
  financials: {
    ...DISH_FINANCIALS,
    labor_cost: '0.00',
    additional_costs: '0.00',
    other_fees: '0.00',
    consolidated_cost: '7.73',
    consolidated_cost_per_portion: '7.73',
    suggested_price: '21.64',
    menu_price: '20.34',
    profit: '12.61',
    margin_percent: '62.0',
    cmv_percent: '38.0',
    health: 'alert',
  },
})
export const Inactive = screen('stockist', RECIPE_ID, { ...RECIPE, is_active: false })
export const SubRecipeEdition = screen('admin', RECIPE_ID, SUB_RECIPE)
/** An old sub-recipe without shelf life: the block asks for a mode (decision 56). */
export const SubRecipeWithoutShelfLife = screen('admin', RECIPE_ID, { ...SUB_RECIPE, shelf_lives: [] })

// --- dish with several portions (Tech-spec 30, frames 08 and 09), fictitious data -------------------

const OF_FOUR: Recipe = {
  ...RECIPE,
  code: 'REC-018',
  name: 'Escondidinho de Carne',
  yield_quantity: '1.000',
  yield_unit: 'un',
  portions: 4,
  financials: { ...RECIPE.financials, labor_cost: '12.00', additional_costs: '0.00', other_fees: '3.00' } as Recipe['financials'],
}
const DIVIDED: SingleDishPreview = {
  portions: 4,
  items: [
    { name: 'Carne seca', unit_before: 'g', gross_before: '800.000', unit_after: 'g', gross_after: '200.000' },
    { name: 'Mandioca', unit_before: 'kg', gross_before: '1.200', unit_after: 'kg', gross_after: '0.300' },
    { name: 'Queijo coalho', unit_before: 'g', gross_before: '200.000', unit_after: 'g', gross_after: '50.000' },
  ],
  before: { labor_cost: '12.00', additional_costs: '0.00', other_fees: '3.00', cost_per_dish: '14.20' },
  after: { labor_cost: '3.00', additional_costs: '0.75', other_fees: '0.00', cost_per_dish: '14.20' },
}

/** The preview is answered here: the story never calls the API. */
function answering(preview: SingleDishPreview, label: string): Pick<Story, 'beforeEach' | 'play'> {
  return {
    beforeEach: () => {
      const original = recipesService.previewSingleDish
      recipesService.previewSingleDish = async () => preview
      return () => {
        recipesService.previewSingleDish = original
      }
    },
    play: async ({ canvas, userEvent }) => {
      await userEvent.click(await canvas.findByRole('button', { name: label }))
    },
  }
}

export const SeveralPortions = screen('admin', RECIPE_ID, OF_FOUR)
/** An old yield: the expected consumption is not 4 times larger. */
export const SeveralPortionsOldYield = screen('stockist', RECIPE_ID, { ...OF_FOUR, yield_quantity: '4.000' })
export const DivideDish: Story = { ...screen('admin', RECIPE_ID, OF_FOUR), ...answering(DIVIDED, 'São de 4: dividir por 4') }
export const KeepQuantities: Story = {
  ...screen('admin', RECIPE_ID, OF_FOUR),
  ...answering({ ...DIVIDED, after: { ...DIVIDED.before, cost_per_dish: '56.80' } }, 'Já são de 1 prato'),
}
