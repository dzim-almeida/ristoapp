import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import { inventoryService } from '../service'
import type { Category, Paginated } from '../types'
import CategoriesView from './CategoriesView.vue'

function category(index: number, overrides: Partial<Category> = {}): Category {
  return {
    id: `7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7${index}`,
    name: `Categoria ${index}`,
    is_active: true,
    item_count: index,
    created_at: '2026-10-07T15:00:00Z',
    updated_at: '2026-10-07T15:00:00Z',
    ...overrides,
  }
}

function page(items: Category[], meta: Partial<Paginated<Category>['meta']> = {}): Paginated<Category> {
  return { data: items, meta: { page: 1, page_size: 20, total_items: items.length, total_pages: 1, ...meta } }
}

let wrapper: VueWrapper | undefined

async function mountView() {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/estoque', name: 'estoque-visao-geral', component: { render: () => null } },
      { path: '/estoque/categorias', name: 'estoque-categorias', component: { render: () => null } },
      { path: '/painel', name: 'painel', component: { render: () => null } },
    ],
  })
  await router.push('/estoque/categorias')
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(CategoriesView)) },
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
  vi.restoreAllMocks()
  history.replaceState({}, '')
})

const button = (text: string) => wrapper!.findAll('button').find((b) => b.text() === text)

describe('CategoriesView', () => {
  // vue-router keeps the page left behind in history.state.back (the memory history of the
  // tests does not, so the test writes it as the web history would)
  it('goes back to the inventory page it came from, filters included', async () => {
    vi.spyOn(inventoryService, 'listCategories').mockResolvedValue(page([category(1)]))
    history.replaceState({ back: '/estoque?status=inactive' }, '')
    await mountView()

    const back = button('Voltar para Estoque')!
    expect(back).toBeDefined()
    await back.trigger('click')
    await flushPromises()

    const router = wrapper!.vm.$router
    expect(router.currentRoute.value.fullPath).toBe('/estoque?status=inactive')
  })

  it.each([
    ['opened by its address', null],
    ['opened from another module', '/painel'],
  ])('has no way back to the inventory when %s', async (_, back) => {
    vi.spyOn(inventoryService, 'listCategories').mockResolvedValue(page([category(1)]))
    history.replaceState({ back }, '')
    await mountView()

    expect(button('Voltar para Estoque')).toBeUndefined()
  })

  it('renders the header, the table and the pagination', async () => {
    // case 30
    vi.spyOn(inventoryService, 'listCategories').mockResolvedValue(page([category(1)], { total_items: 25, total_pages: 2 }))

    await mountView()

    expect(wrapper!.get('h1').text()).toBe('Categorias de Insumo')
    expect(wrapper!.text()).toContain(
      'Organize os insumos do restaurante. Categorias com insumos vinculados podem ser inativadas, mas não excluídas.',
    )
    expect(button('Nova Categoria')).toBeTruthy()
    expect(wrapper!.get('tbody tr').text()).toContain('Categoria 1')
    expect(wrapper!.text()).toContain('Página 1 de 2')
  })

  it('opens an empty dialog on "Nova Categoria"', async () => {
    // case 31
    vi.spyOn(inventoryService, 'listCategories').mockResolvedValue(page([category(1)]))
    await mountView()

    await button('Nova Categoria')!.trigger('click')
    await flushPromises()

    expect(document.querySelector('[role="dialog"]')?.textContent).toContain('Nova Categoria')
    expect(document.querySelector<HTMLInputElement>('[role="dialog"] input[name="name"]')!.value).toBe('')
  })

  it('announces a category created through the dialog', async () => {
    // case 32
    vi.spyOn(inventoryService, 'listCategories').mockResolvedValue(page([category(1)]))
    vi.spyOn(inventoryService, 'createCategory').mockResolvedValue(category(2, { name: 'Congelados' }))
    await mountView()
    await button('Nova Categoria')!.trigger('click')
    await flushPromises()

    const input = document.querySelector<HTMLInputElement>('[role="dialog"] input[name="name"]')!
    input.value = 'Congelados'
    input.dispatchEvent(new Event('input'))
    document.querySelector<HTMLFormElement>('[role="dialog"] form')!.dispatchEvent(new Event('submit', { cancelable: true }))
    await flushPromises()

    expect(wrapper!.text()).toContain('Congelados foi criada.')
  })

  it('shows a load error in place of the table', async () => {
    // case 33
    const list = vi.spyOn(inventoryService, 'listCategories').mockRejectedValue(new Error('Falha'))
    await mountView()

    expect(wrapper!.text()).toContain('Não foi possível carregar as categorias')
    list.mockClear()
    await button('Tentar novamente')!.trigger('click')
    await flushPromises()
    expect(list).toHaveBeenCalled()
  })
})
