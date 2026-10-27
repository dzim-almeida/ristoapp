import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import { recipesService } from '../service'
import type { Paginated, RecipeCategory } from '../types'
import RecipeCategoriesView from './RecipeCategoriesView.vue'

function category(index: number, overrides: Partial<RecipeCategory> = {}): RecipeCategory {
  return {
    id: `7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7${index}`,
    name: `Categoria ${index}`,
    is_active: true,
    recipe_count: index,
    created_at: '2026-10-21T15:00:00Z',
    updated_at: '2026-10-21T15:00:00Z',
    ...overrides,
  }
}

function page(items: RecipeCategory[]): Paginated<RecipeCategory> {
  return { data: items, meta: { page: 1, page_size: 20, total_items: items.length, total_pages: 1 } }
}

const SUGGESTED = ['Entradas', 'Pratos Principais', 'Massas', 'Sobremesas', 'Bebidas', 'Bases, Molhos & Caldos']

let wrapper: VueWrapper | undefined
let router: Router

async function mountView() {
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/fichas-tecnicas', name: 'fichas-tecnicas-visao-geral', component: { render: () => null } },
      { path: '/fichas-tecnicas/categorias', name: 'fichas-tecnicas-categorias', component: { render: () => null } },
    ],
  })
  await router.push('/fichas-tecnicas/categorias')
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(RecipeCategoriesView)) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  await flushPromises()
}

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.restoreAllMocks()
  history.replaceState({}, '')
})

const button = (text: string) => wrapper!.findAll('button').find((candidate) => candidate.text() === text)

describe('RecipeCategoriesView', () => {
  it('shows the header of the recipe categories', async () => {
    vi.spyOn(recipesService, 'listCategories').mockResolvedValue(page([category(1)]))
    await mountView()

    expect(wrapper!.get('h1').text()).toBe('Categorias de Ficha')
    expect(wrapper!.text()).toContain('Módulo culinário')
    expect(wrapper!.text()).toContain(
      'Organize as fichas técnicas do cardápio. Categorias com fichas vinculadas podem ser inativadas, mas não excluídas.',
    )
    expect(button('Nova Categoria')).toBeDefined()
  })

  it('offers the suggested categories on an empty list', async () => {
    // case 10
    vi.spyOn(recipesService, 'listCategories').mockResolvedValue(page([]))
    await mountView()

    expect(wrapper!.text()).toContain('Nenhuma categoria cadastrada.')
    expect(button('Usar categorias sugeridas')).toBeDefined()
  })

  it('creates the six suggested categories and lists them', async () => {
    // case 11
    const created = SUGGESTED.map((name, index) => category(index, { name, recipe_count: 0 }))
    const list = vi.spyOn(recipesService, 'listCategories').mockResolvedValue(page([]))
    const suggest = vi.spyOn(recipesService, 'createSuggestedCategories').mockResolvedValue({ created, skipped: [] })
    await mountView()

    list.mockResolvedValue(page(created))
    await button('Usar categorias sugeridas')!.trigger('click')
    await flushPromises()

    expect(suggest).toHaveBeenCalled()
    expect(wrapper!.text()).toContain('6 categorias sugeridas foram criadas.')
    for (const name of SUGGESTED) expect(wrapper!.text()).toContain(name)
  })

  it('writes the search to the URL after the pause', async () => {
    // case 12
    vi.spyOn(recipesService, 'listCategories').mockResolvedValue(page([category(1)]))
    await mountView()
    vi.useFakeTimers()

    await wrapper!.get('input[type="search"]').setValue('massa')
    await vi.advanceTimersByTimeAsync(300)

    expect(router.currentRoute.value.query).toEqual({ busca: 'massa' })
  })
})
