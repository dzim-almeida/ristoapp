import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import { ApiError } from '@/shared/api/errors'

import { recipesService } from '../service'
import type { Paginated, RecipeCategory } from '../types'
import RecipeCategoriesView from './RecipeCategoriesView.vue'

function category(index: number, overrides: Partial<RecipeCategory> = {}): RecipeCategory {
  return {
    id: `7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7${index}`,
    name: `Categoria ${index}`,
    is_active: true,
    recipe_count: index,
    groups: ['dish'],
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

// Counts of the groups ("N de 15"): the screen reads them apart from the list (Tech-spec 21 §6.2)
function mockCounts(dish: number, production: number) {
  return vi
    .spyOn(recipesService, 'countGroupCategories')
    .mockImplementation(async (group) => (group === 'dish' ? dish : production))
}

async function mountView(url = '/fichas-tecnicas/categorias') {
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/fichas-tecnicas', name: 'fichas-tecnicas-visao-geral', component: { render: () => null } },
      { path: '/fichas-tecnicas/categorias', name: 'fichas-tecnicas-categorias', component: { render: () => null } },
    ],
  })
  await router.push(url)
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

const tab = (name: string) => wrapper!.findAll('[role="radio"]').find((candidate) => candidate.text().startsWith(name))!
const button = (text: string) => wrapper!.findAll('button').find((candidate) => candidate.text() === text)

describe('RecipeCategoriesView', () => {
  it('shows the header of the recipe categories', async () => {
    vi.spyOn(recipesService, 'listCategories').mockResolvedValue(page([category(1)]))
    mockCounts(1, 0)
    await mountView()

    expect(wrapper!.get('h1').text()).toBe('Categorias de Ficha')
    expect(wrapper!.text()).not.toContain('Módulo culinário')
    expect(wrapper!.text()).toContain(
      'Organize as fichas técnicas do cardápio. Categorias com fichas vinculadas podem ser inativadas, mas não excluídas.',
    )
    expect(button('Nova Categoria')).toBeDefined()
    expect(button('Vincular existente')).toBeDefined()
  })

  it('offers the suggested categories on an empty list', async () => {
    // case 10
    vi.spyOn(recipesService, 'listCategories').mockResolvedValue(page([]))
    mockCounts(0, 0)
    await mountView()

    expect(wrapper!.text()).toContain('Nenhuma categoria cadastrada.')
    expect(button('Usar categorias sugeridas')).toBeDefined()
  })

  it('creates the six suggested categories and lists them', async () => {
    // case 11
    const created = SUGGESTED.map((name, index) => category(index, { name, recipe_count: 0 }))
    const list = vi.spyOn(recipesService, 'listCategories').mockResolvedValue(page([]))
    const suggest = vi.spyOn(recipesService, 'createSuggestedCategories').mockResolvedValue({ created, skipped: [] })
    mockCounts(0, 0)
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
    mockCounts(1, 0)
    await mountView()
    vi.useFakeTimers()

    await wrapper!.get('input[type="search"]').setValue('massa')
    await vi.advanceTimersByTimeAsync(300)

    expect(router.currentRoute.value.query).toEqual({ busca: 'massa' })
  })

  it('lists the group of the tab and moves between tabs through the URL, keeping the search', async () => {
    // Tech-spec 21 case 12
    const list = vi.spyOn(recipesService, 'listCategories').mockResolvedValue(page([category(1)]))
    mockCounts(3, 2)
    await mountView('/fichas-tecnicas/categorias?busca=mas')

    expect(list).toHaveBeenLastCalledWith(expect.objectContaining({ group: 'dish', search: 'mas' }))
    // The tabs carry the name alone: the counts are in the limit alert, not in the tabs
    expect(tab('Pratos').text()).toBe('Pratos')
    expect(tab('Produção').text()).toBe('Produção')

    await tab('Produção').trigger('click')
    await flushPromises()

    expect(router.currentRoute.value.query).toEqual({ busca: 'mas', grupo: 'producao' })
    expect(list).toHaveBeenLastCalledWith(expect.objectContaining({ group: 'production', search: 'mas', page: 1 }))
  })

  it('opens on the group of the URL', async () => {
    const list = vi.spyOn(recipesService, 'listCategories').mockResolvedValue(page([]))
    mockCounts(4, 0)
    await mountView('/fichas-tecnicas/categorias?grupo=producao')

    expect(list).toHaveBeenLastCalledWith(expect.objectContaining({ group: 'production' }))
    expect(wrapper!.text()).toContain('Nenhuma categoria em Produção')
    expect(wrapper!.text()).not.toContain('Usar categorias sugeridas')
  })

  it('creates the category in the group of the tab', async () => {
    // Tech-spec 21 case 13
    vi.spyOn(recipesService, 'listCategories').mockResolvedValue(page([]))
    mockCounts(1, 0)
    const create = vi.spyOn(recipesService, 'createCategory').mockResolvedValue(category(5, { name: 'Caldos', groups: ['production'] }))
    await mountView('/fichas-tecnicas/categorias?grupo=producao')

    await button('Nova Categoria')!.trigger('click')
    await flushPromises()
    const input = document.querySelector<HTMLInputElement>('[role="dialog"] input[name="name"]')!
    input.value = 'Caldos'
    input.dispatchEvent(new Event('input'))
    await flushPromises()
    document.querySelector<HTMLFormElement>('[role="dialog"] form')!.dispatchEvent(new Event('submit', { cancelable: true }))
    await flushPromises()

    expect(create).toHaveBeenCalledWith('Caldos', 'production')
  })

  it('blocks the creation and the link at 15 categories and explains how to free a place', async () => {
    // Tech-spec 21 case 16
    vi.spyOn(recipesService, 'listCategories').mockResolvedValue(page([category(1)]))
    mockCounts(15, 3)
    await mountView()

    expect(wrapper!.text()).toContain('Limite de 15 categorias neste grupo atingido. Tire uma categoria do grupo antes de adicionar outra.')
    expect(button('Nova Categoria')!.attributes('disabled')).toBeDefined()
    expect(button('Vincular existente')!.attributes('disabled')).toBeDefined()

    await tab('Produção').trigger('click')
    await flushPromises()

    expect(wrapper!.text()).not.toContain('Limite de 15 categorias')
    expect(button('Nova Categoria')!.attributes('disabled')).toBeUndefined()
  })

  it('links an existing category to the group of the tab', async () => {
    // Tech-spec 21 case 17
    vi.spyOn(recipesService, 'listCategories').mockResolvedValue(page([category(1)]))
    mockCounts(1, 0)
    const linkable = category(2, { name: 'Sopas', groups: ['production'] })
    const find = vi.spyOn(recipesService, 'listLinkableCategories').mockResolvedValue([linkable])
    const link = vi.spyOn(recipesService, 'linkCategoryGroup').mockResolvedValue({ ...linkable, groups: ['dish', 'production'] })
    await mountView()

    await button('Vincular existente')!.trigger('click')
    await flushPromises()
    expect(find).toHaveBeenCalledWith('dish', '')
    expect(document.body.textContent).toContain('Sopas')

    document.querySelector<HTMLButtonElement>('[role="dialog"] button[aria-label="Vincular Sopas a Pratos"]')!.click()
    await flushPromises()

    expect(link).toHaveBeenCalledWith(linkable.id, 'dish')
    expect(wrapper!.text()).toContain('«Sopas» entrou no grupo Pratos.')
    expect(document.querySelector('[role="dialog"]')).toBeNull()
  })

  it('keeps the link dialog open with the API message when the group is full', async () => {
    vi.spyOn(recipesService, 'listCategories').mockResolvedValue(page([category(1)]))
    mockCounts(1, 0)
    const linkable = category(2, { name: 'Sopas', groups: ['production'] })
    vi.spyOn(recipesService, 'listLinkableCategories').mockResolvedValue([linkable])
    const message = 'Este grupo já tem 15 categorias.'
    vi.spyOn(recipesService, 'linkCategoryGroup').mockRejectedValue(new ApiError(409, 'RECIPE_GROUP_CATEGORY_LIMIT_REACHED', message))
    await mountView()

    await button('Vincular existente')!.trigger('click')
    await flushPromises()
    document.querySelector<HTMLButtonElement>('[role="dialog"] button[aria-label="Vincular Sopas a Pratos"]')!.click()
    await flushPromises()

    expect(document.querySelector('[role="dialog"]')?.textContent).toContain(message)
  })

  async function openUnlink(name: string) {
    await wrapper!.get(`button[aria-label="Ações para ${name}"]`).trigger('keydown', { key: 'Enter' })
    await new Promise((resolve) => setTimeout(resolve, 0))
    const item = [...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((node) => node.textContent?.trim() === 'Tirar do grupo')!
    item.click()
    await flushPromises()
  }

  it('asks before taking the category out of the group and announces it', async () => {
    // Tech-spec 21 case 18
    vi.spyOn(recipesService, 'listCategories').mockResolvedValue(page([category(1, { name: 'Massas' })]))
    mockCounts(1, 0)
    const unlink = vi.spyOn(recipesService, 'unlinkCategoryGroup').mockResolvedValue()
    await mountView()
    await openUnlink('Massas')

    const dialog = document.querySelector('[role="alertdialog"], [role="dialog"]')!
    expect(dialog.textContent).toContain('Tirar «Massas» do grupo Pratos?')
    expect(dialog.textContent).toContain('As fichas de Pratos não podem usar esta categoria depois.')
    expect(unlink).not.toHaveBeenCalled()

    ;[...dialog.querySelectorAll('button')].find((node) => node.textContent?.trim() === 'Tirar do grupo')!.click()
    await flushPromises()

    expect(unlink).toHaveBeenCalledWith(category(1).id, 'dish')
    expect(wrapper!.text()).toContain('«Massas» saiu do grupo Pratos.')
  })

  it('explains with the API message when the group has recipes of the category', async () => {
    // Tech-spec 21 case 19
    vi.spyOn(recipesService, 'listCategories').mockResolvedValue(page([category(1, { name: 'Massas' })]))
    mockCounts(1, 0)
    const message = 'Há 4 fichas de Pratos nesta categoria. Troque a categoria delas antes de tirar do grupo.'
    vi.spyOn(recipesService, 'unlinkCategoryGroup').mockRejectedValue(new ApiError(409, 'CATEGORY_IN_USE_IN_RECIPE_GROUP', message))
    await mountView()
    await openUnlink('Massas')

    const dialog = document.querySelector('[role="alertdialog"], [role="dialog"]')!
    ;[...dialog.querySelectorAll('button')].find((node) => node.textContent?.trim() === 'Tirar do grupo')!.click()
    await flushPromises()

    const explanation = document.querySelector('[role="dialog"]')!
    expect(explanation.textContent).toContain(message)
    expect(explanation.textContent).toContain('Entendi')
  })

  it('warns in the rename dialog when the category is in both groups', async () => {
    vi.spyOn(recipesService, 'listCategories').mockResolvedValue(page([category(1, { name: 'Massas', groups: ['dish', 'production'] })]))
    mockCounts(1, 1)
    await mountView()
    await wrapper!.get('button[aria-label="Ações para Massas"]').trigger('keydown', { key: 'Enter' })
    await new Promise((resolve) => setTimeout(resolve, 0))
    ;[...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((node) => node.textContent?.trim() === 'Renomear')!.click()
    await flushPromises()

    expect(document.querySelector('[role="dialog"]')?.textContent).toContain('o novo nome vale nos dois grupos')
  })
})
