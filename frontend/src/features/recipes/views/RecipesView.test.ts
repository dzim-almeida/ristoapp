import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { recipesService } from '../service'
import type { Paginated, RecipeListItem } from '../types'
import RecipesView from './RecipesView.vue'

function recipe(index: number): RecipeListItem {
  return {
    id: `3fa85f64-5717-4562-b3fc-2c963f66afa${index}`,
    code: `REC-00${index}`,
    name: `Ficha ${index}`,
    recipe_type: 'final_dish',
    category: { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e', name: 'Massas', is_active: true },
    is_active: true,
    cost_per_portion: '26.80',
    menu_price: '89.00',
    cmv_percent: '30.1',
    health: 'balanced',
    missing_cost: false,
    has_shelf_life: null,
  }
}

function page(items: RecipeListItem[], total = items.length): Paginated<RecipeListItem> {
  return { data: items, meta: { page: 1, page_size: 20, total_items: total, total_pages: Math.ceil(total / 20) } }
}

let wrapper: VueWrapper | undefined
let router: Router

async function mountView(role: Role = 'admin', path = '/fichas-tecnicas') {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role },
  })
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/fichas-tecnicas', name: 'fichas-tecnicas-visao-geral', component: { render: () => null } },
      { path: '/fichas-tecnicas/categorias', name: 'fichas-tecnicas-categorias', component: { render: () => null } },
      { path: '/fichas-tecnicas/modos-conservacao', name: 'fichas-tecnicas-modos-conservacao', component: { render: () => null } },
      { path: '/fichas-tecnicas/nova', name: 'ficha-tecnica-nova', component: { render: () => null } },
      { path: '/fichas-tecnicas/importar', name: 'fichas-tecnicas-importar', component: { render: () => null } },
      { path: '/fichas-tecnicas/:recipeId', name: 'ficha-tecnica', component: { render: () => null } },
    ],
  })
  await router.push(path)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(RecipesView)) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  await flushPromises()
}

const button = (text: string) => wrapper!.findAll('button').find((candidate) => candidate.text() === text)

beforeEach(() => {
  setActivePinia(createPinia())
  vi.spyOn(recipesService, 'getSummary').mockImplementation(async (type) => ({
    total_recipes: type === 'final_dish' ? 38 : 12,
    average_cmv_percent: type === 'final_dish' ? '30.1' : null,
    average_profit: type === 'final_dish' ? '62.20' : null,
    without_shelf_life: type === 'sub_recipe' ? 3 : null,
    counts: { final_dish: 38, sub_recipe: 12 },
  }))
  vi.spyOn(recipesService, 'listCategoryOptions').mockResolvedValue([])
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('RecipesView', () => {
  it('renders the header, cards, count and range for an admin', async () => {
    vi.spyOn(recipesService, 'listRecipes').mockResolvedValue(page([recipe(1), recipe(2)], 38))
    await mountView('admin')

    expect(wrapper!.get('h1').text()).toBe('Visão Geral de Fichas Técnicas')
    expect(button('Categorias')).toBeDefined()
    // Tech-spec 11 case 1
    expect(button('Modos de conservação')).toBeDefined()
    expect(button('Ficha técnica')).toBeDefined()
    expect(wrapper!.findAll('[data-part="summary"] > li')).toHaveLength(3)
    // The range of the page in the table footer (UI 15 D5: no count in the toolbar)
    expect(wrapper!.get('[data-part="range"]').text()).toBe('Exibindo 1–2 de 38 pratos')
  })

  it('shows no notice of an import: the result has its own screen now (Tech-spec 29)', async () => {
    window.history.replaceState({ recipeImportNotice: '1 ficha técnica cadastrada com sucesso.' }, '')
    await mountView('admin')

    expect(wrapper!.text()).not.toContain('cadastrada com sucesso')
  })

  it('keeps the search and the filters inside the table card', async () => {
    // Manual test 2026-10-26, item 1: the table keeps the pattern of the stock overview
    vi.spyOn(recipesService, 'listRecipes').mockResolvedValue(page([recipe(1)]))
    await mountView('admin')

    const card = wrapper!.get('[data-part="recipes-card"]')
    expect(card.find('input[type="search"]').exists()).toBe(true)
    expect(card.find('[data-part="toolbar"]').exists()).toBe(true)
    expect(card.find('table').exists()).toBe(true)
    // Same pattern as the stock table (round 2): no visible title or badge above the toolbar
    expect(card.get('h2').classes()).toContain('sr-only')
    expect(card.find('[data-part="shown-count"]').exists()).toBe(false)
    expect(card.find('[data-part="count"]').exists()).toBe(false)
  })

  it('shows "Ficha técnica" but not "Categorias" to a stockist', async () => {
    // case 13
    vi.spyOn(recipesService, 'listRecipes').mockResolvedValue(page([recipe(1)]))
    await mountView('stockist')

    expect(button('Ficha técnica')).toBeDefined()
    expect(button('Categorias')).toBeUndefined()
    expect(button('Modos de conservação')).toBeUndefined()
  })

  it('gives the cook one card, no health filter and no buttons, never sending the health', async () => {
    const list = vi.spyOn(recipesService, 'listRecipes').mockResolvedValue(page([recipe(1)]))
    await mountView('cook', '/fichas-tecnicas?saude=alerta')

    expect(wrapper!.findAll('[data-part="summary"] > li')).toHaveLength(1)
    expect(wrapper!.text()).not.toContain('Toda saúde financeira')
    expect(button('Ficha técnica')).toBeUndefined()
    expect(list).toHaveBeenLastCalledWith(expect.objectContaining({ health: null }))
    // F15 (2026-12-04): the cook does not see costs, so the subtitle does not promise them
    expect(wrapper!.get('header p.text-text-muted').text()).toBe('Padronização de receitas e rendimento da cozinha.')
  })

  it('offers the first recipe to who writes when the company has none', async () => {
    // case 14
    vi.spyOn(recipesService, 'listRecipes').mockResolvedValue(page([]))
    await mountView('stockist')

    expect(wrapper!.text()).toContain('Nenhum prato cadastrado')
    expect(wrapper!.text()).toContain('Os pratos cadastrados aparecem aqui com custo, preço de venda e CMV.')
    expect(wrapper!.findAll('button').filter((candidate) => candidate.text() === 'Ficha técnica')).toHaveLength(2)
  })

  it('opens on the dishes tab, with the tabs named alone, and asks only for the dishes', async () => {
    // Tech-spec 21 cases 3 and 4
    const list = vi.spyOn(recipesService, 'listRecipes').mockResolvedValue(page([recipe(1)], 38))
    await mountView('admin')

    expect(wrapper!.get('[role="radio"][aria-checked="true"]').text()).toBe('Pratos')
    expect(wrapper!.findAll('[role="radio"]').map((tab) => tab.text())).toEqual(['Pratos', 'Produção'])
    expect(list).toHaveBeenLastCalledWith(expect.objectContaining({ type: 'final_dish' }))
    expect(wrapper!.findAll('[data-part="summary"] dt').map((label) => label.text())).toEqual([
      'Total de pratos',
      'CMV do cardápio',
      'Lucro líquido unitário',
    ])
  })

  it('switches to the production tab: its cards, its columns, its noun and a clean category and health', async () => {
    // Tech-spec 21 cases 5, 6 and 7
    const sub = { ...recipe(7), recipe_type: 'sub_recipe' as const, menu_price: null, cmv_percent: null, health: null, has_shelf_life: true }
    const list = vi.spyOn(recipesService, 'listRecipes').mockResolvedValue(page([recipe(1)], 38))
    await mountView('admin', '/fichas-tecnicas?busca=mol&categoria=7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e&saude=alerta&status=ativas')

    list.mockResolvedValue(page([sub], 12))
    await wrapper!.findAll('[role="radio"]').find((tab) => tab.text().startsWith('Produção'))!.trigger('click')
    await flushPromises()

    expect(router.currentRoute.value.query).toEqual({ busca: 'mol', status: 'ativas', tipo: 'sub-receita' })
    expect(list).toHaveBeenLastCalledWith(expect.objectContaining({ type: 'sub_recipe', categoryId: null, health: null, search: 'mol', page: 1 }))
    expect(wrapper!.findAll('[data-part="summary"] dt').map((label) => label.text())).toEqual(['Total de preparos', 'Sem validade'])
    const headers = wrapper!.findAll('th').map((cell) => cell.text())
    expect(headers).toContain('Custo por dose')
    expect(headers).not.toContain('Preço de venda')
    expect(headers).not.toContain('CMV %')
    expect(wrapper!.text()).not.toContain('Toda saúde financeira')
    expect(wrapper!.get('[data-part="range"]').text()).toBe('Exibindo 1–1 de 12 preparos')
  })

  it('lets the old tipo=sub-receita link open on the production tab, and drops the health there', async () => {
    // Tech-spec 21 cases 2 and 7
    const list = vi.spyOn(recipesService, 'listRecipes').mockResolvedValue(page([]))
    await mountView('admin', '/fichas-tecnicas?tipo=sub-receita&saude=alerta')

    expect(wrapper!.get('[role="radio"][aria-checked="true"]').text()).toContain('Produção')
    expect(list).toHaveBeenLastCalledWith(expect.objectContaining({ type: 'sub_recipe', health: null }))
    expect(router.currentRoute.value.query).toEqual({ tipo: 'sub-receita' })
    expect(wrapper!.text()).toContain('Nenhum preparo cadastrado')
    expect(wrapper!.text()).toContain('Os preparos de produção aparecem aqui com custo por dose e validade.')
  })

  it('reads only the categories of the group of the tab', async () => {
    // Tech-spec 21 case 9
    vi.spyOn(recipesService, 'listRecipes').mockResolvedValue(page([recipe(1)]))
    const options = vi.mocked(recipesService.listCategoryOptions)
    await mountView('admin')
    expect(options).toHaveBeenLastCalledWith('dish')

    await wrapper!.findAll('[role="radio"]').find((tab) => tab.text().startsWith('Produção'))!.trigger('click')
    await flushPromises()
    expect(options).toHaveBeenLastCalledWith('production')
  })

  it('opens the form already in the type of the tab', async () => {
    // Tech-spec 21 case 10
    vi.spyOn(recipesService, 'listRecipes').mockResolvedValue(page([recipe(1)]))
    await mountView('admin', '/fichas-tecnicas?tipo=sub-receita')

    await button('Ficha técnica')!.trigger('click')
    await flushPromises()

    expect(router.currentRoute.value.name).toBe('ficha-tecnica-nova')
    expect(router.currentRoute.value.query).toEqual({ tipo: 'sub-receita' })
  })

  it('keeps the tabs named alone when the summary failed', async () => {
    vi.spyOn(recipesService, 'listRecipes').mockResolvedValue(page([recipe(1)]))
    vi.spyOn(recipesService, 'getSummary').mockRejectedValue(new ApiError(0, 'NETWORK_ERROR', 'Sem conexão.'))
    await mountView('admin')

    expect(wrapper!.findAll('[role="radio"]').map((tab) => tab.text())).toEqual(['Pratos', 'Produção'])
  })

  it('explains a filter without results and clears it', async () => {
    // case 15
    vi.spyOn(recipesService, 'listRecipes').mockResolvedValue(page([]))
    await mountView('admin', '/fichas-tecnicas?busca=lagosta')

    expect(wrapper!.text()).toContain('Nenhuma ficha encontrada com os filtros atuais.')
    await button('Limpar filtros')!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({})
  })

  it('shows the load error with "Tentar de novo"', async () => {
    // case 16
    const list = vi.spyOn(recipesService, 'listRecipes').mockRejectedValue(new ApiError(0, 'NETWORK_ERROR', 'Sem conexão.'))
    await mountView('admin')

    expect(wrapper!.text()).toContain('Não foi possível carregar as fichas técnicas.')
    list.mockResolvedValue(page([recipe(1)]))
    await button('Tentar de novo')!.trigger('click')
    await flushPromises()
    expect(wrapper!.text()).toContain('Ficha 1')
  })
})
