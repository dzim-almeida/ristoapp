import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { AxiosError, AxiosHeaders } from 'axios'
import { afterEach, beforeAll, describe, expect, it, vi } from 'vitest'
import { h, nextTick, ref } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { CATEGORY_GONE_NOTICE, SEARCH_DEBOUNCE_MS } from '../constants'
import { inventoryService } from '../service'
import type { Category, GroupDetail, Paginated } from '../types'
import LinkCategoryDialog from './LinkCategoryDialog.vue'

const GROUP_ID = '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e'
const DETAIL: GroupDetail = {
  id: GROUP_ID,
  name: 'Carnes e Aves',
  is_system: false,
  counts_in_cmv: true,
  category_count: 1,
  item_count: 0,
  created_at: '2026-10-07T15:00:00Z',
  updated_at: '2026-10-07T15:00:00Z',
  categories: [],
}

function category(index: number, overrides: Partial<Category> = {}): Category {
  return {
    id: `5c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7${index}`,
    name: `Categoria ${index}`,
    is_active: true,
    item_count: index,
    created_at: '2026-10-07T15:00:00Z',
    updated_at: '2026-10-07T15:00:00Z',
    ...overrides,
  }
}

function page(items: Category[]): Paginated<Category> {
  return { data: items, meta: { page: 1, page_size: 100, total_items: items.length, total_pages: 1 } }
}

function apiError(status: number, code: string, message: string, field: string | null = null): AxiosError {
  const headers = new AxiosHeaders()
  return new AxiosError(message, 'ERR', undefined, undefined, {
    status,
    statusText: '',
    headers,
    config: { headers },
    data: { success: false, error: { code, message, field, details: [] } },
  })
}

function setup(linkedIds: string[] = []) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const invalidate = vi.spyOn(queryClient, 'invalidateQueries')
  const open = ref(true)
  const saved = vi.fn()
  const groupGone = vi.fn()
  const wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(LinkCategoryDialog, {
            open: open.value,
            'onUpdate:open': (value: boolean) => (open.value = value),
            groupId: GROUP_ID,
            linkedIds,
            onSaved: saved,
            onGroupGone: groupGone,
          }),
        ),
    },
    { attachTo: document.body, global: { plugins: [[VueQueryPlugin, { queryClient }]] } },
  )
  return { wrapper, open, saved, groupGone, invalidate }
}

const dialog = () => document.querySelector('[role="dialog"]')!
const dialogText = () => dialog().textContent ?? ''
const alertText = () => dialog().querySelector('[role="alert"], [role="status"]')?.textContent ?? ''
const nameInput = () => dialog().querySelector<HTMLInputElement>('input[name="name"]')!
const comboInput = () => dialog().querySelector<HTMLInputElement>('input[role="combobox"]')!
const options = () => [...document.querySelectorAll('[role="option"]')]
const button = (text: string) => [...dialog().querySelectorAll('button')].find((b) => b.textContent?.trim() === text)

const wait = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms))

async function typeName(value: string) {
  nameInput().value = value
  nameInput().dispatchEvent(new Event('input'))
  await nextTick()
}

async function submitCreate() {
  dialog().querySelector<HTMLFormElement>('form')!.dispatchEvent(new Event('submit', { cancelable: true }))
  await flushPromises()
}

async function openLinkTab() {
  const tab = [...dialog().querySelectorAll<HTMLElement>('[role="radio"]')].find((radio) => radio.textContent?.includes('Vincular existente'))!
  tab.click()
  await flushPromises()
}

/** Types in the combobox and waits for the pause of the search and for the list. */
async function search(term: string) {
  comboInput().focus()
  comboInput().value = term
  comboInput().dispatchEvent(new Event('input'))
  await nextTick()
  await wait(SEARCH_DEBOUNCE_MS + 50)
  await flushPromises()
}

async function choose(label: string) {
  comboInput().focus()
  comboInput().click()
  await flushPromises()
  const option = options().find((item) => item.textContent?.includes(label))!
  option.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, pointerType: 'mouse' }))
  ;(option as HTMLElement).click()
  await flushPromises()
}

beforeAll(() => {
  // jsdom has no scrollIntoView; reka-ui calls it on the highlighted item
  Element.prototype.scrollIntoView = () => {}
})

afterEach(() => {
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('LinkCategoryDialog · "Criar nova"', () => {
  it('opens on "Criar nova"; creates the category in the group', async () => {
    // case 27
    const create = vi.spyOn(inventoryService, 'createAndLinkCategory').mockResolvedValue(DETAIL)
    const { open, saved } = setup()
    await flushPromises()
    expect(dialogText()).toContain('Adicionar Categoria')
    expect(dialogText()).toContain('Nome da categoria')
    expect(button('Adicionar')).toBeTruthy()

    await typeName('Folhas')
    await submitCreate()

    expect(create).toHaveBeenCalledWith(GROUP_ID, 'Folhas')
    expect(saved).toHaveBeenCalledWith('Folhas', 'created')
    expect(open.value).toBe(false)
  })

  it('refuses an empty name without calling the API', async () => {
    // case 28
    const create = vi.spyOn(inventoryService, 'createAndLinkCategory')
    setup()
    await flushPromises()

    await submitCreate()

    expect(dialogText()).toContain('Informe o nome da categoria.')
    expect(create).not.toHaveBeenCalled()
  })

  it('shows a repeated name with the fixed text of the screen and focuses the field', async () => {
    // case 29
    vi.spyOn(inventoryService, 'createAndLinkCategory').mockRejectedValue(
      apiError(409, 'CATEGORY_ALREADY_EXISTS', 'Já existe uma categoria inativa com este nome. Reative-a na tela de categorias.', 'name'),
    )
    const { open } = setup()
    await flushPromises()

    await typeName('Folhas')
    await submitCreate()

    expect(dialogText()).toContain('Já existe uma categoria com esse nome. Use "Vincular existente".')
    expect(dialogText()).not.toContain('tela de categorias')
    expect(document.activeElement).toBe(nameInput())
    expect(open.value).toBe(true)
  })

  it.each([
    ['GROUP_CATEGORY_LIMIT_REACHED', 'Limite de 15 categorias neste grupo atingido. Desvincule uma categoria sem insumos.'],
    ['GROUP_SYSTEM_LOCKED', 'O grupo Produção é mantido pelo sistema e não pode ser alterado.'],
  ])('shows %s in an alert with the API message', async (code, message) => {
    // case 30
    vi.spyOn(inventoryService, 'createAndLinkCategory').mockRejectedValue(apiError(409, code, message))
    const { open } = setup()
    await flushPromises()

    await typeName('Folhas')
    await submitCreate()

    expect(alertText()).toContain(message)
    expect(open.value).toBe(true)
  })

  it('closes and tells "groupGone" when the group no longer exists', async () => {
    // case 36
    vi.spyOn(inventoryService, 'createAndLinkCategory').mockRejectedValue(apiError(404, 'GROUP_NOT_FOUND', 'Grupo não encontrado.'))
    const { open, groupGone } = setup()
    await flushPromises()

    await typeName('Folhas')
    await submitCreate()

    expect(groupGone).toHaveBeenCalled()
    expect(open.value).toBe(false)
  })
})

describe('LinkCategoryDialog · "Vincular existente"', () => {
  const FRIOS = category(1, { name: 'Frios', item_count: 12 })
  const LATICINIOS = category(2, { name: 'Laticínios', item_count: 1, is_active: false })
  const LINKED = category(3, { name: 'Frutas' })

  it('searches after the pause, hides the linked ones and shows the count of each', async () => {
    // case 31
    const list = vi.spyOn(inventoryService, 'listLinkableCategories').mockResolvedValue(page([FRIOS, LATICINIOS, LINKED]))
    setup([LINKED.id])
    await flushPromises()
    await openLinkTab()

    await search('fri')

    expect(list).toHaveBeenLastCalledWith('fri')
    const texts = options().map((item) => item.textContent ?? '')
    expect(texts).toHaveLength(2)
    expect(texts[0]).toContain('Frios')
    expect(texts[0]).toContain('12 insumos')
    expect(texts[1]).toContain('1 insumo')
    expect(texts.join(' ')).not.toContain('Frutas')
  })

  it('disables "Vincular" until a category is chosen, then links it', async () => {
    // case 32
    vi.spyOn(inventoryService, 'listLinkableCategories').mockResolvedValue(page([FRIOS, LATICINIOS]))
    const link = vi.spyOn(inventoryService, 'linkCategory').mockResolvedValue(DETAIL)
    const { open, saved } = setup()
    await flushPromises()
    await openLinkTab()
    expect(button('Vincular')!.hasAttribute('disabled')).toBe(true)

    await choose('Frios')
    expect(button('Vincular')!.hasAttribute('disabled')).toBe(false)
    button('Vincular')!.click()
    await flushPromises()

    expect(link).toHaveBeenCalledWith(GROUP_ID, FRIOS.id)
    expect(saved).toHaveBeenCalledWith('Frios', 'linked')
    expect(open.value).toBe(false)
  })

  it('marks an inactive category', async () => {
    // case 33
    vi.spyOn(inventoryService, 'listLinkableCategories').mockResolvedValue(page([FRIOS, LATICINIOS]))
    setup()
    await flushPromises()
    await openLinkTab()
    comboInput().focus()
    comboInput().click()
    await flushPromises()

    const [active, inactive] = options().map((item) => item.textContent ?? '')
    expect(active).not.toContain('Inativa')
    expect(inactive).toContain('Inativa')
  })

  it('shows "already in the group" on the field and reads the list again', async () => {
    // case 34
    const list = vi.spyOn(inventoryService, 'listLinkableCategories').mockResolvedValue(page([FRIOS]))
    vi.spyOn(inventoryService, 'linkCategory').mockRejectedValue(
      apiError(409, 'CATEGORY_ALREADY_IN_GROUP', 'Esta categoria já está neste grupo.', 'category_id'),
    )
    const { open } = setup()
    await flushPromises()
    await openLinkTab()
    await choose('Frios')
    list.mockClear()

    button('Vincular')!.click()
    await flushPromises()

    expect(dialogText()).toContain('Esta categoria já está neste grupo.')
    expect(list).toHaveBeenCalled()
    expect(open.value).toBe(true)
  })

  it('tells the category is gone in an alert and reads the list again', async () => {
    // case 35
    const list = vi.spyOn(inventoryService, 'listLinkableCategories').mockResolvedValue(page([FRIOS]))
    vi.spyOn(inventoryService, 'linkCategory').mockRejectedValue(apiError(404, 'CATEGORY_NOT_FOUND', 'Categoria não encontrada.', 'category_id'))
    setup()
    await flushPromises()
    await openLinkTab()
    await choose('Frios')
    list.mockClear()

    button('Vincular')!.click()
    await flushPromises()

    expect(alertText()).toContain(CATEGORY_GONE_NOTICE)
    expect(list).toHaveBeenCalled()
  })

  it('closes and tells "groupGone" when the group no longer exists', async () => {
    // case 36
    vi.spyOn(inventoryService, 'listLinkableCategories').mockResolvedValue(page([FRIOS]))
    vi.spyOn(inventoryService, 'linkCategory').mockRejectedValue(apiError(404, 'GROUP_NOT_FOUND', 'Grupo não encontrado.'))
    const { open, groupGone } = setup()
    await flushPromises()
    await openLinkTab()
    await choose('Frios')

    button('Vincular')!.click()
    await flushPromises()

    expect(groupGone).toHaveBeenCalled()
    expect(open.value).toBe(false)
  })

  it('shows the empty texts with and without a search', async () => {
    // case 31
    vi.spyOn(inventoryService, 'listLinkableCategories').mockResolvedValue(page([]))
    setup()
    await flushPromises()
    await openLinkTab()
    comboInput().focus()
    comboInput().click()
    await flushPromises()
    expect(document.body.textContent).toContain('Nenhuma categoria disponível para vincular.')

    await search('xyz')
    expect(document.body.textContent).toContain('Nenhuma categoria encontrada.')
  })
})

describe('LinkCategoryDialog · tabs', () => {
  it('clears errors and text when switching tabs, and reopens on "Criar nova"', async () => {
    // case 37
    vi.spyOn(inventoryService, 'listLinkableCategories').mockResolvedValue(page([category(1, { name: 'Frios' })]))
    vi.spyOn(inventoryService, 'createAndLinkCategory').mockRejectedValue(apiError(409, 'GROUP_CATEGORY_LIMIT_REACHED', 'Limite atingido.'))
    const { open } = setup()
    await flushPromises()
    await typeName('Folhas')
    await submitCreate()
    expect(alertText()).toContain('Limite atingido.')

    await openLinkTab()
    expect(alertText()).not.toContain('Limite atingido.')
    await choose('Frios')
    expect(comboInput().value).toBe('Frios')

    const create = [...dialog().querySelectorAll<HTMLElement>('[role="radio"]')].find((radio) => radio.textContent?.includes('Criar nova'))!
    create.click()
    await flushPromises()
    expect(nameInput().value).toBe('')

    await openLinkTab()
    expect(comboInput().value).toBe('')
    expect(button('Vincular')!.hasAttribute('disabled')).toBe(true)

    open.value = false
    await flushPromises()
    open.value = true
    await flushPromises()
    expect(nameInput()).toBeTruthy()
    expect(dialogText()).not.toContain('Limite atingido.')
  })
})
