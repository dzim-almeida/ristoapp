import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { useRecipesApi } from '../composables/useRecipesApi'
import { deviceRecipesService } from '../device/service'
import { DEVICE_RECIPE_ROUTE_NAME, DEVICE_RECIPES_ROUTE_NAME } from '../route'
import { recipesService } from '../service'
import type { Paginated, Recipe, RecipeListItem } from '../types'
import RecipeDetailView from './RecipeDetailView.vue'
import RecipesView from './RecipesView.vue'

const RECIPE_ID = '11111111-1111-4111-8111-111111111111'

const ROW: RecipeListItem = {
  id: RECIPE_ID,
  code: 'REC-004',
  name: 'Molho Rústico',
  recipe_type: 'sub_recipe',
  category: { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e', name: 'Molhos', is_active: true },
  is_active: true,
  cost_per_portion: null,
  menu_price: null,
  cmv_percent: null,
  health: null,
  missing_cost: false,
  has_shelf_life: true,
  consolidated_cost: null,
  yield_quantity: '2.500',
  yield_unit: 'kg',
  cost_per_unit: null,
  shelf_lives: [{ name: 'Refrigerado', shelf_life: { value: 3, unit: 'days', hours: 72 } }],
}

const RECIPE: Recipe = {
  id: RECIPE_ID,
  code: 'REC-004',
  recipe_type: 'final_dish',
  name: 'Risoto de Cogumelos',
  category: { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e', name: 'Pratos', is_active: true },
  is_active: true,
  serving_container: null,
  description: null,
  yield_quantity: '0.350',
  yield_unit: 'kg',
  portions: 1,
  prep_time_minutes: 35,
  inventory_item: null,
  items: [],
  steps: [{ position: 1, text: 'Refogar o arroz' }],
  shelf_lives: [],
  missing_cost: false,
  financials: null,
  created_at: '2026-10-22T15:00:00Z',
  updated_at: '2026-10-22T15:00:00Z',
}

const page = (items: RecipeListItem[]): Paginated<RecipeListItem> => ({
  data: items,
  meta: { page: 1, page_size: 20, total_items: items.length, total_pages: 1 },
})

const device = { device: true, public: true }
let router: Router
let wrapper: VueWrapper | undefined

async function mountAt(path: string) {
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      {
        path: '/dispositivo/fichas',
        meta: device,
        component: RouterView,
        children: [
          { path: '', name: DEVICE_RECIPES_ROUTE_NAME, component: RecipesView, meta: device },
          { path: ':recipeId', name: DEVICE_RECIPE_ROUTE_NAME, component: RecipeDetailView, props: true, meta: device },
        ],
      },
    ],
  })
  await router.push(path)
  wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(RouterView)) }, {
    attachTo: document.body,
    global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
  })
  await flushPromises()
}

const text = () => document.body.textContent ?? ''
const buttons = () => [...document.querySelectorAll('button')].map((button) => button.textContent?.trim() ?? '')

beforeEach(() => {
  setActivePinia(createPinia())
  vi.spyOn(deviceRecipesService, 'listRecipes').mockResolvedValue(page([ROW]))
  vi.spyOn(deviceRecipesService, 'listCategoryOptions').mockResolvedValue([])
  vi.spyOn(deviceRecipesService, 'getRecipe').mockResolvedValue(RECIPE)
  for (const name of ['listRecipes', 'getSummary', 'getRecipe', 'getHistory', 'listCategoryOptions'] as const) vi.spyOn(recipesService, name)
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('recipes on the device', () => {
  it('reads through the device service on a device route', async () => {
    // Tech-spec 16 · case 1
    let api!: ReturnType<typeof useRecipesApi>
    const Probe = defineComponent(() => {
      api = useRecipesApi()
      return () => null
    })
    router = createRouter({ history: createMemoryHistory(), routes: [{ path: '/dispositivo/fichas', component: Probe, meta: device }] })
    await router.push('/dispositivo/fichas')
    wrapper = mount({ render: () => h(RouterView) }, { global: { plugins: [router] } })
    await flushPromises()

    expect(api.device).toBe(true)
    expect(api.reader).toBe(deviceRecipesService)
    expect([api.canEdit.value, api.isAdmin.value, api.canViewCosts.value]).toEqual([false, false, false])
  })

  it('lists the recipes without "Nova ficha técnica", the summary nor the app service', async () => {
    // Tech-spec 16 · case 2
    await mountAt('/dispositivo/fichas')

    expect(text()).toContain('Molho Rústico')
    expect(buttons()).not.toContain('Nova ficha técnica')
    // Tech-spec 36 · cases 8 and 13: its own columns, no money, and "fichas" in the footer
    const headers = [...document.querySelectorAll('th')].map((cell) => cell.textContent?.trim())
    expect(headers).toEqual(['Ficha técnica', 'Categoria', 'Tipo', 'Rendimento', 'Validade', 'Situação', 'Ações'])
    expect(text()).toContain('2,5 kg')
    expect(text()).not.toContain('R$')
    expect(document.querySelector('[data-part="range"]')!.textContent).toContain('ficha')
    expect(buttons()).not.toContain('Categorias')
    expect(recipesService.getSummary).not.toHaveBeenCalled()
    expect(recipesService.listRecipes).not.toHaveBeenCalled()
    const link = document.querySelector<HTMLAnchorElement>('tbody a')!
    expect(link.getAttribute('href')).toBe(`/dispositivo/fichas/${RECIPE_ID}`)
  })

  it('opens the recipe to read, without values nor actions (Tech-spec 16 · case 3, Tech-spec 38 · case 5)', async () => {
    await mountAt(`/dispositivo/fichas/${RECIPE_ID}`)

    expect(deviceRecipesService.getRecipe).toHaveBeenCalledWith(RECIPE_ID)
    expect(document.querySelector('h1')!.textContent).toBe('Risoto de Cogumelos')
    expect(text()).toContain('Refogar o arroz')
    expect(document.querySelector('input, textarea')).toBeNull()
    expect(buttons()).toEqual(['Voltar para Fichas Técnicas'])
    expect(text()).not.toMatch(/R\$|CMV|Custo|Histórico/)
    expect(recipesService.getRecipe).not.toHaveBeenCalled()
    expect(recipesService.getHistory).not.toHaveBeenCalled()
  })

  it('opens a preparation of the composition in the area of the device (Tech-spec 38 · case 5)', async () => {
    const line = (position: number, name: string, subRecipeId: string | null): Recipe['items'][number] => ({
      id: `2222222${position}-2222-4222-8222-222222222222`,
      position,
      inventory_item: {
        id: `3333333${position}-3333-4333-8333-333333333333`,
        name,
        kind: subRecipeId ? 'semi_prepared' : 'raw',
        unit: 'kg',
        is_active: true,
        sub_recipe_id: subRecipeId,
      },
      unit: 'kg',
      gross_quantity: '0.120',
      net_quantity: '0.120',
      correction_factor: '1.0000',
      cost: null,
      missing_cost: false,
    })
    const MOLHO_ID = '99999999-1111-4111-8111-111111111111'
    vi.mocked(deviceRecipesService.getRecipe).mockResolvedValue({ ...RECIPE, items: [line(1, 'Arroz Arbóreo', null), line(2, 'Molho Rústico', MOLHO_ID)] })
    await mountAt(`/dispositivo/fichas/${RECIPE_ID}`)

    expect(text()).toContain('Arroz Arbóreo')
    const links = [...document.querySelectorAll('tbody a')].map((link) => link.getAttribute('href'))
    expect(links).toEqual([`/dispositivo/fichas/${MOLHO_ID}`])
  })

  it('keeps the actions of the app for who could see them', async () => {
    // Tech-spec 16 · case 4
    useAuthStore().setSession({
      access_token: 't',
      token_type: 'bearer',
      user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
      company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'admin', is_owner: false },
    })
    let api!: ReturnType<typeof useRecipesApi>
    const Probe = defineComponent(() => {
      api = useRecipesApi()
      return () => null
    })
    router = createRouter({ history: createMemoryHistory(), routes: [{ path: '/fichas-tecnicas', component: Probe }] })
    await router.push('/fichas-tecnicas')
    wrapper = mount({ render: () => h(RouterView) }, { global: { plugins: [router] } })
    await flushPromises()

    expect(api.reader).toBe(recipesService)
    expect([api.canEdit.value, api.isAdmin.value, api.canViewCosts.value]).toEqual([true, true, true])
  })
})
