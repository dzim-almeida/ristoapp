import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'

import { SEARCH_DEBOUNCE_MS } from '../constants'
import GroupFilters from '../components/GroupFilters.vue'
import { inventoryService } from '../service'
import type { Group, GroupOption, Paginated } from '../types'
import GroupsView from './GroupsView.vue'

function group(index: number, overrides: Partial<Group> = {}): Group {
  return {
    id: `7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7${index}`,
    name: `Grupo ${index}`,
    is_system: false,
    counts_in_cmv: true,
    category_count: index,
    item_count: 0,
    created_at: '2026-10-07T15:00:00Z',
    updated_at: '2026-10-07T15:00:00Z',
    ...overrides,
  }
}

function page(items: Group[], meta: Partial<Paginated<Group>['meta']> = {}): Paginated<Group> {
  return { data: items, meta: { page: 1, page_size: 20, total_items: items.length, total_pages: 1, ...meta } }
}

function optionsOf(count: number): GroupOption[] {
  return Array.from({ length: count }, (_, index) => ({
    id: `1c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d${String(index).padStart(2, '0')}`,
    name: `Grupo ${index}`,
    is_system: false,
  }))
}

let wrapper: VueWrapper | undefined
let router: Router

async function mountView(path = '/estoque/grupos', role: Role = 'admin') {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role, is_owner: false },
  })
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/estoque', name: 'estoque-visao-geral', component: { render: () => null } },
      { path: '/estoque/grupos', name: 'estoque-grupos', component: { render: () => null } },
      { path: '/estoque/grupos/:groupId', name: 'estoque-grupo', component: { render: () => null } },
      { path: '/painel', name: 'painel', component: { render: () => null } },
    ],
  })
  await router.push(path)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(GroupsView)) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  await flushPromises()
}

beforeEach(() => {
  setActivePinia(createPinia())
  vi.spyOn(inventoryService, 'listGroupOptions').mockResolvedValue(optionsOf(6))
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
  history.replaceState({}, '')
})

const button = (text: string) => wrapper!.findAll('button').find((b) => b.text() === text)
const wait = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms))

describe('GroupsView', () => {
  it('renders the header, the table and the footer for the admin', async () => {
    // case 50
    vi.spyOn(inventoryService, 'listGroups').mockResolvedValue(page(Array.from({ length: 6 }, (_, index) => group(index + 1))))

    await mountView()

    expect(wrapper!.get('h1').text()).toBe('Grupos de Insumo')
    expect(wrapper!.text()).toContain('Organize os insumos do restaurante em até 10 grupos. Cada grupo tem as suas categorias.')
    expect(button('Novo Grupo')).toBeTruthy()
    expect(wrapper!.findAll('tbody tr')).toHaveLength(6)
    expect(wrapper!.text()).toContain('Exibindo 1 a 6 de 6 grupos')
  })

  it('shows the counter of the company, from the options', async () => {
    // case 51
    vi.spyOn(inventoryService, 'listGroups').mockResolvedValue(page([group(1)]))

    await mountView()

    expect(wrapper!.get('[data-part="header-actions"]').text()).toContain('6 de 10 grupos')
    expect(wrapper!.text()).not.toContain('Limite de grupos atingido')
    expect(button('Novo Grupo')!.attributes('disabled')).toBeUndefined()
  })

  it('warns and blocks "Novo Grupo" at 10 of 10', async () => {
    // case 52
    vi.mocked(inventoryService.listGroupOptions).mockResolvedValue(optionsOf(10))
    vi.spyOn(inventoryService, 'listGroups').mockResolvedValue(page([group(1)]))

    await mountView()

    expect(wrapper!.get('[data-part="header-actions"]').text()).toContain('10 de 10 grupos')
    expect(button('Novo Grupo')!.attributes('disabled')).toBeDefined()
    expect(wrapper!.text()).toContain('Limite de grupos atingido')
    expect(wrapper!.text()).toContain('Exclua um grupo sem insumos para poder criar outro.')
  })

  it('searches into the URL after the pause, without changing the counter', async () => {
    // case 53
    const list = vi.spyOn(inventoryService, 'listGroups').mockResolvedValue(page([group(1)]))
    await mountView()
    const options = vi.mocked(inventoryService.listGroupOptions)
    const optionCalls = options.mock.calls.length

    const input = wrapper!.get('input[type="search"]')
    await input.setValue('carnes')
    await wait(SEARCH_DEBOUNCE_MS + 50)
    await flushPromises()

    expect(router.currentRoute.value.query).toEqual({ busca: 'carnes' })
    expect(list).toHaveBeenLastCalledWith({ search: 'carnes', page: 1, cmv: 'all' })
    expect(wrapper!.get('[data-part="header-actions"]').text()).toContain('6 de 10 grupos')
    expect(options.mock.calls.length).toBe(optionCalls)
  })

  it('filters by CMV into the URL and goes back to page 1', async () => {
    // Inventory 51 · case 02
    const list = vi.spyOn(inventoryService, 'listGroups').mockResolvedValue(page([group(1)], { page: 2, total_pages: 3, total_items: 50 }))
    await mountView('/estoque/grupos?pagina=2')

    wrapper!.getComponent(GroupFilters).vm.$emit('update:cmv', 'no')
    await flushPromises()

    expect(router.currentRoute.value.query).toEqual({ cmv: 'nao' })
    expect(list).toHaveBeenLastCalledWith({ search: '', page: 1, cmv: 'no' })
    expect(wrapper!.getComponent(GroupFilters).props('cmv')).toBe('no')
  })

  it('reads the CMV filter of the address and clears it with "Limpar filtros"', async () => {
    // Inventory 51 · case 05
    const list = vi.spyOn(inventoryService, 'listGroups').mockResolvedValueOnce(page([])).mockResolvedValue(page([group(1)]))
    await mountView('/estoque/grupos?cmv=sim')
    expect(list).toHaveBeenCalledWith({ search: '', page: 1, cmv: 'yes' })
    expect(wrapper!.text()).toContain('Nenhum grupo encontrado')

    await button('Limpar filtros')!.trigger('click')
    await flushPromises()

    expect(router.currentRoute.value.query).toEqual({})
    expect(list).toHaveBeenLastCalledWith({ search: '', page: 1, cmv: 'all' })
    expect(wrapper!.getComponent(GroupFilters).props('cmv')).toBe('all')
  })

  it.each(['stockist', 'cook'] as const)('is read only for a %s', async (role) => {
    // case 54
    vi.spyOn(inventoryService, 'listGroups').mockResolvedValue(page([group(1), group(2, { name: 'Preparos', is_system: true })]))

    await mountView('/estoque/grupos', role)

    expect(wrapper!.find('[data-part="header-actions"]').exists()).toBe(false)
    expect(button('Novo Grupo')).toBeUndefined()
    expect(wrapper!.text()).not.toContain('de 10 grupos')
    expect(wrapper!.findAll('thead th').map((cell) => cell.text())).not.toContain('Ações')
    expect(wrapper!.findAll('tbody tr')).toHaveLength(2)
  })

  it('announces a group created and a group renamed through the dialog', async () => {
    // case 55
    vi.spyOn(inventoryService, 'listGroups').mockResolvedValue(page([group(1)]))
    vi.spyOn(inventoryService, 'createGroup').mockResolvedValue(group(2, { name: 'Congelados' }))
    vi.spyOn(inventoryService, 'renameGroup').mockResolvedValue(group(1, { name: 'Carnes e Ovos' }))
    await mountView()

    await button('Novo Grupo')!.trigger('click')
    await flushPromises()
    const dialog = () => document.querySelector('[role="dialog"]')!
    const input = () => dialog().querySelector<HTMLInputElement>('input[name="name"]')!
    input().value = 'Congelados'
    input().dispatchEvent(new Event('input'))
    dialog().querySelector('form')!.dispatchEvent(new Event('submit', { cancelable: true }))
    await flushPromises()
    expect(wrapper!.text()).toContain('Congelados foi criado.')

    await wrapper!.get('button[aria-label="Ações para Grupo 1"]').trigger('keydown', { key: 'Enter' })
    await wait(0)
    ;[...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((item) => item.textContent?.includes('Renomear'))!.click()
    await flushPromises()
    expect(input().value).toBe('Grupo 1')
    input().value = 'Carnes e Ovos'
    input().dispatchEvent(new Event('input'))
    dialog().querySelector('form')!.dispatchEvent(new Event('submit', { cancelable: true }))
    await flushPromises()
    expect(wrapper!.text()).toContain('Carnes e Ovos foi renomeado.')
  })

  it('shows a load error in place of the table, with a retry', async () => {
    // case 56
    const list = vi.spyOn(inventoryService, 'listGroups').mockRejectedValue(new Error('Falha'))
    await mountView()

    expect(wrapper!.text()).toContain('Não foi possível carregar os grupos')
    list.mockClear()
    await button('Tentar novamente')!.trigger('click')
    await flushPromises()
    expect(list).toHaveBeenCalled()
  })

  // vue-router keeps the page left behind in history.state.back (the memory history of the
  // tests does not, so the test writes it as the web history would)
  it('goes back to the inventory overview it came from', async () => {
    // case 57
    vi.spyOn(inventoryService, 'listGroups').mockResolvedValue(page([group(1)]))
    history.replaceState({ back: '/estoque?status=inactive' }, '')
    await mountView()

    await button('Voltar para Estoque')!.trigger('click')
    await flushPromises()

    expect(router.currentRoute.value.fullPath).toBe('/estoque')
  })

  it('goes back to the inventory overview also when it came from a group detail', async () => {
    // the overview is the way back, not the page left behind (the group detail)
    vi.spyOn(inventoryService, 'listGroups').mockResolvedValue(page([group(1)]))
    history.replaceState({ back: `/estoque/grupos/${group(1).id}` }, '')
    await mountView()

    await button('Voltar para Estoque')!.trigger('click')
    await flushPromises()

    expect(router.currentRoute.value.fullPath).toBe('/estoque')
  })

  it('opens the group detail with "Visualizar", as the click on its name does', async () => {
    const one = group(1, { name: 'Bebidas' })
    vi.spyOn(inventoryService, 'listGroups').mockResolvedValue(page([one]))
    await mountView()

    await wrapper!.get('button[aria-label="Ações para Bebidas"]').trigger('keydown', { key: 'Enter' })
    await wait(0)
    ;[...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((item) => item.textContent?.trim() === 'Visualizar')!.click()
    await flushPromises()

    expect(router.currentRoute.value.name).toBe('estoque-grupo')
    expect(router.currentRoute.value.params.groupId).toBe(one.id)
  })

  it.each([
    ['opened by its address', null],
    ['opened from another module', '/painel'],
    ['opened from the group list itself', '/estoque/grupos?busca=a'],
  ])('has no way back to the inventory when %s', async (_, back) => {
    // case 57
    vi.spyOn(inventoryService, 'listGroups').mockResolvedValue(page([group(1)]))
    history.replaceState({ back }, '')
    await mountView()

    expect(button('Voltar para Estoque')).toBeUndefined()
  })

  it('moves to the last page when the page asked is past the end', async () => {
    // case 58
    vi.spyOn(inventoryService, 'listGroups').mockResolvedValue(page([group(1)], { page: 5, total_items: 25, total_pages: 2 }))

    await mountView('/estoque/grupos?pagina=5')

    expect(router.currentRoute.value.query).toEqual({ pagina: '2' })
  })

  it('shows the empty state of a company with no groups, with and without the button', async () => {
    // case 59
    vi.spyOn(inventoryService, 'listGroups').mockResolvedValue(page([]))
    vi.mocked(inventoryService.listGroupOptions).mockResolvedValue([])

    await mountView()
    expect(wrapper!.text()).toContain('Nenhum grupo cadastrado')
    expect(wrapper!.text()).toContain('0 de 10 grupos')
    expect(wrapper!.findAll('button').filter((b) => b.text() === 'Novo Grupo')).toHaveLength(2)
    wrapper!.unmount()
    document.body.innerHTML = ''
    setActivePinia(createPinia())

    await mountView('/estoque/grupos', 'stockist')
    expect(wrapper!.text()).toContain('Nenhum grupo cadastrado')
    expect(wrapper!.text()).toContain('Peça ao administrador para cadastrar os grupos.')
    expect(button('Novo Grupo')).toBeUndefined()
  })

  it('explains a group with items and offers a way to its items', async () => {
    // Inventory 48 · case 40, on the screen
    const full = group(1, { item_count: 42, name: 'Bebidas' })
    vi.spyOn(inventoryService, 'listGroups').mockResolvedValue(page([full]))
    const remove = vi.spyOn(inventoryService, 'deleteGroup')
    await mountView()

    await wrapper!.get('button[aria-label="Ações para Bebidas"]').trigger('keydown', { key: 'Enter' })
    await wait(0)
    ;[...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((item) => item.textContent?.includes('Excluir'))!.click()
    await flushPromises()

    const dialog = document.querySelector('[role="dialog"]')!
    expect(dialog.textContent).toContain('Não é possível excluir Bebidas')
    expect(dialog.textContent).toContain('Este grupo tem 42 insumos.')
    expect(remove).not.toHaveBeenCalled()
    ;[...dialog.querySelectorAll('button')].find((b) => b.textContent?.trim() === 'Ver insumos')!.click()
    await flushPromises()

    expect(router.currentRoute.value.fullPath).toBe('/estoque')
  })

  it('deletes a group with no items after the confirmation', async () => {
    // Inventory 48 · case 38, on the screen
    vi.spyOn(inventoryService, 'listGroups').mockResolvedValue(page([group(1, { name: 'Bebidas', category_count: 2 })]))
    const remove = vi.spyOn(inventoryService, 'deleteGroup').mockResolvedValue()
    await mountView()

    await wrapper!.get('button[aria-label="Ações para Bebidas"]').trigger('keydown', { key: 'Enter' })
    await wait(0)
    ;[...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((item) => item.textContent?.includes('Excluir'))!.click()
    await flushPromises()
    const dialog = document.querySelector('[role="alertdialog"], [role="dialog"]')!
    expect(dialog.textContent).toContain('Excluir Bebidas?')
    ;[...dialog.querySelectorAll('button')].find((b) => b.textContent?.trim() === 'Excluir')!.click()
    await flushPromises()

    expect(remove).toHaveBeenCalledWith(group(1).id)
    expect(wrapper!.text()).toContain('Bebidas foi excluído.')
  })
})
