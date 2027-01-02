import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { AxiosError, AxiosHeaders } from 'axios'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'

import CategoryFilters from '../components/CategoryFilters.vue'
import { inventoryService } from '../service'
import type { Category, GroupCategory, GroupDetail, Paginated } from '../types'
import GroupDetailView from './GroupDetailView.vue'

const GROUP_ID = '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e'

function category(index: number, overrides: Partial<GroupCategory> = {}): GroupCategory {
  return { id: `5c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d${String(index).padStart(2, '0')}`, name: `Categoria ${index}`, is_active: true, item_count: 0, ...overrides }
}

const SIX = [
  category(1, { name: 'Aves', item_count: 14 }),
  category(2, { name: 'Bovinos' }),
  category(3, { name: 'Peixes' }),
  category(4, { name: 'Suínos' }),
  category(5, { name: 'Embutidos' }),
  category(6, { name: 'Miúdos', is_active: false }),
]

function detail(categories: GroupCategory[], overrides: Partial<GroupDetail> = {}): GroupDetail {
  return {
    id: GROUP_ID,
    name: 'Carnes e Aves',
    is_system: false,
    counts_in_cmv: true,
    category_count: categories.length,
    item_count: 14,
    created_at: '2026-10-07T15:00:00Z',
    updated_at: '2026-10-07T15:00:00Z',
    categories,
    ...overrides,
  }
}

function apiError(status: number, code: string, message: string): AxiosError {
  const headers = new AxiosHeaders()
  return new AxiosError(message, 'ERR', undefined, undefined, {
    status,
    statusText: '',
    headers,
    config: { headers },
    data: { success: false, error: { code, message, field: null, details: [] } },
  })
}

function linkable(items: Category[]): Paginated<Category> {
  return { data: items, meta: { page: 1, page_size: 100, total_items: items.length, total_pages: 1 } }
}

let wrapper: VueWrapper | undefined
let router: Router

async function mountView(role: Role = 'admin', groupId = GROUP_ID) {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role, is_owner: false },
  })
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/estoque/grupos', name: 'estoque-grupos', component: { render: () => null } },
      { path: '/estoque/grupos/:groupId', name: 'estoque-grupo', component: { render: () => null } },
      { path: '/estoque', name: 'estoque-visao-geral', component: { render: () => null } },
    ],
  })
  await router.push(`/estoque/grupos/${groupId}`)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(GroupDetailView, { groupId })) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  await flushPromises()
}

beforeAll(() => {
  // jsdom has no scrollIntoView; reka-ui calls it on the highlighted item
  Element.prototype.scrollIntoView = () => {}
})

beforeEach(() => {
  setActivePinia(createPinia())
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
const rows = () => wrapper!.findAll('tbody tr')

async function openRowMenu(name: string, item: string) {
  await wrapper!.get(`button[aria-label="Ações para ${name}"]`).trigger('keydown', { key: 'Enter' })
  await wait(0)
  ;[...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((el) => el.textContent?.includes(item))!.click()
  await flushPromises()
}

describe('GroupDetailView', () => {
  it('shows the group and its categories to the admin, the inactive one muted', async () => {
    // case 60
    vi.spyOn(inventoryService, 'getGroup').mockResolvedValue(detail(SIX))

    await mountView()

    expect(wrapper!.get('h1').text()).toBe('Carnes e Aves Conta no CMV')
    expect(wrapper!.get('[data-part="header-actions"]').text()).toContain('6 de 15 categorias')
    expect(button('Renomear Grupo')).toBeTruthy()
    expect(button('Adicionar Categoria')!.attributes('disabled')).toBeUndefined()
    expect(button('Voltar para Grupos')).toBeTruthy()
    expect(rows()).toHaveLength(6)
    expect(rows()[5]!.text()).toContain('Inativa')
    expect(rows()[0]!.findAll('td').map((cell) => cell.text()).slice(0, 2)).toEqual(['Aves', '14'])
    expect(wrapper!.text()).toContain('Exibindo 1 a 6 de 6 categorias')
  })

  const confirmButton = (label: string) =>
    [...document.querySelectorAll('[role="alertdialog"] button')].find((b) => b.textContent?.trim() === label) as HTMLElement | undefined

  describe('CMV option (Inventory 51)', () => {
    it('takes a marked group out of the CMV after the confirmation', async () => {
      // case 06
      vi.spyOn(inventoryService, 'getGroup').mockResolvedValue(detail(SIX))
      const set = vi.spyOn(inventoryService, 'setGroupCmv').mockResolvedValue({ ...detail(SIX), counts_in_cmv: false })
      await mountView()

      await button('Tirar do CMV')!.trigger('click')
      await flushPromises()
      const dialog = document.querySelector('[role="alertdialog"]')!
      expect(dialog.textContent).toContain('Tirar Carnes e Aves do CMV?')
      expect(dialog.textContent).toContain('Ciclos já fechados não mudam.')
      vi.mocked(inventoryService.getGroup).mockResolvedValue(detail(SIX, { counts_in_cmv: false }))
      confirmButton('Tirar do CMV')!.dispatchEvent(new MouseEvent('click', { bubbles: true }))
      await flushPromises()

      expect(set).toHaveBeenCalledWith(GROUP_ID, false)
      expect(wrapper!.text()).toContain('Carnes e Aves saiu do CMV.')
      expect(wrapper!.get('h1').text()).toContain('Fora do CMV')
      expect(button('Incluir no CMV')).toBeTruthy()
    })

    it('does nothing when the confirmation is cancelled', async () => {
      // case 07
      vi.spyOn(inventoryService, 'getGroup').mockResolvedValue(detail(SIX))
      const set = vi.spyOn(inventoryService, 'setGroupCmv')
      await mountView()

      await button('Tirar do CMV')!.trigger('click')
      await flushPromises()
      confirmButton('Cancelar')!.dispatchEvent(new MouseEvent('click', { bubbles: true }))
      await flushPromises()

      expect(set).not.toHaveBeenCalled()
      expect(document.querySelector('[role="alertdialog"]')).toBeNull()
    })

    it('includes an unmarked group straight away, with no confirmation', async () => {
      // case 08
      vi.spyOn(inventoryService, 'getGroup').mockResolvedValue(detail(SIX, { counts_in_cmv: false }))
      const set = vi.spyOn(inventoryService, 'setGroupCmv').mockResolvedValue({ ...detail(SIX), counts_in_cmv: true })
      await mountView()

      await button('Incluir no CMV')!.trigger('click')
      await flushPromises()

      expect(document.querySelector('[role="alertdialog"]')).toBeNull()
      expect(set).toHaveBeenCalledWith(GROUP_ID, true)
      expect(wrapper!.text()).toContain('Carnes e Aves agora conta no CMV.')
    })

    it('lets the admin change the system group, which stays locked for the rest', async () => {
      // case 09
      vi.spyOn(inventoryService, 'getGroup').mockResolvedValue(detail([category(1)], { name: 'Preparos', is_system: true }))

      await mountView()

      expect(button('Tirar do CMV')).toBeTruthy()
      expect(button('Renomear Grupo')).toBeUndefined()
      expect(button('Adicionar Categoria')).toBeUndefined()
    })

    it.each(['stockist', 'cook'] as const)('shows the badge and the help to the %s, without the button', async (role) => {
      // case 10
      vi.spyOn(inventoryService, 'getGroup').mockResolvedValue(detail(SIX))

      await mountView(role)

      expect(wrapper!.get('h1').text()).toContain('Conta no CMV')
      expect(wrapper!.find('[data-part="cmv-help"]').exists()).toBe(true)
      expect(button('Tirar do CMV')).toBeUndefined()
      expect(button('Incluir no CMV')).toBeUndefined()
    })

    it('explains what the option means, marked and unmarked', async () => {
      // case 11
      const get = vi.spyOn(inventoryService, 'getGroup').mockResolvedValue(detail(SIX))
      await mountView()
      expect(wrapper!.get('[data-part="cmv-help"]').text()).toBe(
        'Os insumos deste grupo entram na contagem completa, no fechamento e no CMV.',
      )
      wrapper!.unmount()

      get.mockResolvedValue(detail(SIX, { counts_in_cmv: false }))
      await mountView()
      expect(wrapper!.get('[data-part="cmv-help"]').text()).toBe(
        'Os insumos deste grupo continuam no estoque, mas ficam fora da contagem completa, do fechamento e do CMV.',
      )
    })

    it('tells the admin when the group is gone, and when he cannot do it', async () => {
      // case 12, through the view
      vi.spyOn(inventoryService, 'getGroup').mockResolvedValue(detail(SIX, { counts_in_cmv: false }))
      const set = vi.spyOn(inventoryService, 'setGroupCmv').mockRejectedValueOnce(apiError(403, 'FORBIDDEN_ROLE', 'x'))
      await mountView()

      await button('Incluir no CMV')!.trigger('click')
      await flushPromises()
      expect(wrapper!.text()).toContain('Você não pode fazer esta ação.')

      set.mockRejectedValueOnce(apiError(404, 'GROUP_NOT_FOUND', 'x'))
      await button('Incluir no CMV')!.trigger('click')
      await flushPromises()
      expect(wrapper!.text()).toContain('Grupo não encontrado')
    })
  })

  it('shows the system group read only, with the info alert', async () => {
    // case 61
    vi.spyOn(inventoryService, 'getGroup').mockResolvedValue(
      detail([category(1, { name: 'Molhos', item_count: 3 })], { name: 'Preparos', is_system: true }),
    )

    await mountView()

    expect(wrapper!.get('h1').text()).toContain('Preparos')
    expect(wrapper!.get('h1').text()).toContain('Sistema')
    expect(wrapper!.text()).toContain('Categorias gerenciadas pelas fichas')
    expect(wrapper!.text()).toContain('edite a ficha técnica')
    expect(wrapper!.get('[data-part="header-actions"]').text()).toContain('1 de 15 categorias')
    expect(button('Renomear Grupo')).toBeUndefined()
    expect(button('Adicionar Categoria')).toBeUndefined()
    expect(wrapper!.findAll('thead th').map((cell) => cell.text())).not.toContain('Ações')
  })

  it('warns and blocks "Adicionar Categoria" at 15 of 15', async () => {
    // case 62
    vi.spyOn(inventoryService, 'getGroup').mockResolvedValue(detail(Array.from({ length: 15 }, (_, index) => category(index + 1))))

    await mountView()

    expect(wrapper!.get('[data-part="header-actions"]').text()).toContain('15 de 15 categorias')
    expect(button('Adicionar Categoria')!.attributes('disabled')).toBeDefined()
    expect(wrapper!.text()).toContain('Limite de categorias atingido')
    expect(wrapper!.text()).toContain('Desvincule uma categoria sem insumos deste grupo para poder adicionar outra.')
  })

  it.each([
    ['admin', 'Adicione categorias para classificar os insumos do grupo', true],
    ['stockist', 'O administrador ainda não adicionou categorias a este grupo.', false],
    ['cook', 'O administrador ainda não adicionou categorias a este grupo.', false],
  ] as const)('shows the empty state of a group with no categories to the %s', async (role, text, hasButton) => {
    // case 63
    vi.spyOn(inventoryService, 'getGroup').mockResolvedValue(detail([]))

    await mountView(role)

    expect(wrapper!.text()).toContain('Nenhuma categoria neste grupo')
    expect(wrapper!.text()).toContain(text)
    expect(wrapper!.findAll('tbody button').length > 0 || Boolean(button('Adicionar Categoria'))).toBe(hasButton)
    expect(wrapper!.text()).not.toContain('Exibindo')
  })

  it('shows the empty state of the system group with no categories', async () => {
    // case 63
    vi.spyOn(inventoryService, 'getGroup').mockResolvedValue(detail([], { name: 'Preparos', is_system: true }))

    await mountView()

    expect(wrapper!.text()).toContain('As categorias deste grupo vêm das fichas de preparo.')
  })

  it('filters on screen by search (no accents) and by status, keeps the URL, and clears', async () => {
    // case 64
    vi.spyOn(inventoryService, 'getGroup').mockResolvedValue(detail(SIX))
    await mountView()
    const before = router.currentRoute.value.fullPath

    await wrapper!.get('input[type="search"]').setValue('mi')
    expect(rows().map((row) => row.text())).toEqual([expect.stringContaining('Miúdos')])
    expect(wrapper!.text()).toContain('Exibindo 1 a 1 de 1 categoria')

    await wrapper!.get('input[type="search"]').setValue('')
    wrapper!.getComponent(CategoryFilters).vm.$emit('update:status', 'inactive')
    await flushPromises()
    expect(rows()).toHaveLength(1)
    expect(rows()[0]!.text()).toContain('Miúdos')

    await wrapper!.get('input[type="search"]').setValue('aves')
    expect(wrapper!.text()).toContain('Nenhuma categoria encontrada')
    await button('Limpar filtros')!.trigger('click')
    await flushPromises()
    expect(rows()).toHaveLength(6)
    expect(router.currentRoute.value.fullPath).toBe(before)
  })

  it.each(['stockist', 'cook'] as const)('is read only for a %s', async (role) => {
    // case 65
    vi.spyOn(inventoryService, 'getGroup').mockResolvedValue(detail(SIX))

    await mountView(role)

    expect(wrapper!.find('[data-part="header-actions"]').exists()).toBe(false)
    expect(wrapper!.text()).not.toContain('de 15 categorias')
    expect(button('Renomear Grupo')).toBeUndefined()
    expect(button('Adicionar Categoria')).toBeUndefined()
    expect(wrapper!.findAll('thead th').map((cell) => cell.text())).not.toContain('Ações')
    expect(rows()).toHaveLength(6)
  })

  it('renames the group and shows the new name', async () => {
    // case 66
    const get = vi.spyOn(inventoryService, 'getGroup').mockResolvedValue(detail(SIX))
    vi.spyOn(inventoryService, 'renameGroup').mockResolvedValue(detail(SIX, { name: 'Carnes e Ovos' }))
    await mountView()

    await button('Renomear Grupo')!.trigger('click')
    await flushPromises()
    const dialog = document.querySelector('[role="dialog"]')!
    const input = dialog.querySelector<HTMLInputElement>('input[name="name"]')!
    expect(input.value).toBe('Carnes e Aves')
    get.mockResolvedValue(detail(SIX, { name: 'Carnes e Ovos' }))
    input.value = 'Carnes e Ovos'
    input.dispatchEvent(new Event('input'))
    dialog.querySelector('form')!.dispatchEvent(new Event('submit', { cancelable: true }))
    await flushPromises()

    expect(inventoryService.renameGroup).toHaveBeenCalledWith(GROUP_ID, 'Carnes e Ovos')
    expect(wrapper!.get('h1').text()).toBe('Carnes e Ovos Conta no CMV')
    expect(wrapper!.text()).toContain('Carnes e Ovos foi renomeado.')
  })

  it('renames a category from the row menu', async () => {
    // case 67
    vi.spyOn(inventoryService, 'getGroup').mockResolvedValue(detail(SIX))
    const rename = vi.spyOn(inventoryService, 'renameCategory').mockResolvedValue({
      id: SIX[0]!.id, name: 'Frango', is_active: true, item_count: 14, created_at: '2026-10-07T15:00:00Z', updated_at: '2026-10-07T15:00:00Z',
    })
    await mountView()

    await openRowMenu('Aves', 'Renomear')
    const dialog = document.querySelector('[role="dialog"]')!
    const input = dialog.querySelector<HTMLInputElement>('input[name="name"]')!
    expect(dialog.textContent).toContain('Renomear Categoria')
    expect(input.value).toBe('Aves')
    input.value = 'Frango'
    input.dispatchEvent(new Event('input'))
    dialog.querySelector('form')!.dispatchEvent(new Event('submit', { cancelable: true }))
    await flushPromises()

    expect(rename).toHaveBeenCalledWith(SIX[0]!.id, 'Frango')
    expect(wrapper!.text()).toContain('Frango foi renomeada.')
  })

  it('adds a category by creating it and by linking an existing one', async () => {
    // case 68
    const get = vi.spyOn(inventoryService, 'getGroup').mockResolvedValue(detail(SIX))
    vi.spyOn(inventoryService, 'createAndLinkCategory').mockResolvedValue(detail(SIX))
    vi.spyOn(inventoryService, 'linkCategory').mockResolvedValue(detail(SIX))
    vi.spyOn(inventoryService, 'listLinkableCategories').mockResolvedValue(
      linkable([{ id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Frios', is_active: true, item_count: 4, created_at: '2026-10-07T15:00:00Z', updated_at: '2026-10-07T15:00:00Z' }]),
    )
    await mountView()

    await button('Adicionar Categoria')!.trigger('click')
    await flushPromises()
    let dialog = document.querySelector('[role="dialog"]')!
    const input = dialog.querySelector<HTMLInputElement>('input[name="name"]')!
    input.value = 'Folhas'
    input.dispatchEvent(new Event('input'))
    get.mockClear()
    dialog.querySelector('form')!.dispatchEvent(new Event('submit', { cancelable: true }))
    await flushPromises()
    expect(wrapper!.text()).toContain('Folhas foi criada e adicionada ao grupo.')
    expect(get).toHaveBeenCalled()

    await button('Adicionar Categoria')!.trigger('click')
    await flushPromises()
    dialog = document.querySelector('[role="dialog"]')!
    ;[...dialog.querySelectorAll<HTMLElement>('[role="radio"]')].find((radio) => radio.textContent?.includes('Vincular existente'))!.click()
    await flushPromises()
    const combo = dialog.querySelector<HTMLInputElement>('input[role="combobox"]')!
    combo.focus()
    combo.click()
    await flushPromises()
    const option = document.querySelector<HTMLElement>('[role="option"]')!
    option.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, pointerType: 'mouse' }))
    option.click()
    await flushPromises()
    ;[...dialog.querySelectorAll('button')].find((b) => b.textContent?.trim() === 'Vincular')!.click()
    await flushPromises()

    expect(wrapper!.text()).toContain('Frios foi vinculada ao grupo.')
  })

  it('shows "Grupo não encontrado" when the group is gone on load, with a way back', async () => {
    // case 69
    vi.spyOn(inventoryService, 'getGroup').mockRejectedValue(apiError(404, 'GROUP_NOT_FOUND', 'Grupo não encontrado.'))

    await mountView()

    expect(wrapper!.get('h1').text()).toBe('Grupo não encontrado')
    expect(wrapper!.text()).toContain('Este grupo não existe mais ou foi excluído.')
    await button('Voltar para Grupos')!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.fullPath).toBe('/estoque/grupos')
  })

  it('shows "Grupo não encontrado" for an id that is not a UUID, without asking the API', async () => {
    // case 69
    const get = vi.spyOn(inventoryService, 'getGroup')

    await mountView('admin', 'not-a-uuid')

    expect(wrapper!.get('h1').text()).toBe('Grupo não encontrado')
    expect(get).not.toHaveBeenCalled()
  })

  it('shows "Grupo não encontrado" when an action finds the group gone', async () => {
    // case 69
    vi.spyOn(inventoryService, 'getGroup').mockResolvedValue(detail(SIX))
    vi.spyOn(inventoryService, 'unlinkCategory').mockRejectedValue(apiError(404, 'GROUP_NOT_FOUND', 'Grupo não encontrado.'))
    await mountView()

    await openRowMenu('Bovinos', 'Desvincular')
    ;[...document.querySelectorAll('[role="alertdialog"] button')].find((b) => b.textContent?.trim() === 'Desvincular')!.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    await flushPromises()

    expect(wrapper!.get('h1').text()).toBe('Grupo não encontrado')
  })

  it('shows a load error with a retry', async () => {
    const get = vi.spyOn(inventoryService, 'getGroup').mockRejectedValue(new Error('Falha'))
    await mountView()

    expect(wrapper!.text()).toContain('Não foi possível carregar o grupo')
    get.mockClear()
    await button('Tentar novamente')!.trigger('click')
    await flushPromises()
    expect(get).toHaveBeenCalled()
  })

  it('goes back to the group list with its search when it came from there', async () => {
    // case 70
    vi.spyOn(inventoryService, 'getGroup').mockResolvedValue(detail(SIX))
    history.replaceState({ back: '/estoque/grupos?busca=carnes&pagina=2' }, '')
    await mountView()

    await button('Voltar para Grupos')!.trigger('click')
    await flushPromises()

    expect(router.currentRoute.value.fullPath).toBe('/estoque/grupos?busca=carnes&pagina=2')
  })

  it.each([
    ['opened by its address', null],
    ['opened from another page', '/estoque'],
  ])('goes back to the clean group list when %s', async (_, back) => {
    // case 70
    vi.spyOn(inventoryService, 'getGroup').mockResolvedValue(detail(SIX))
    history.replaceState({ back }, '')
    await mountView()

    await button('Voltar para Grupos')!.trigger('click')
    await flushPromises()

    expect(router.currentRoute.value.fullPath).toBe('/estoque/grupos')
  })
})
