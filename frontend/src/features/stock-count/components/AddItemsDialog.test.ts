import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'

import { BaseInput, BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { CATEGORIES, GROUP_ITEMS, ITEM_OPTIONS, page } from '../test-support/fixtures'
import { stockCountService } from '../service'
import type { ItemOption } from '../types'
import AddItemsDialog from './AddItemsDialog.vue'

let wrapper: VueWrapper | undefined
let added: ItemOption[][] = []

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

beforeEach(() => {
  added = []
  vi.spyOn(stockCountService, 'searchItems').mockResolvedValue(page(ITEM_OPTIONS))
  vi.spyOn(stockCountService, 'listCategoryOptions').mockResolvedValue(CATEGORIES)
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

async function openDialog(existingIds: string[] = [GROUP_ITEMS[1]!.item_id]) {
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(AddItemsDialog, {
            open: true,
            groupName: 'Bebidas do Salão',
            existingIds,
            onAdd: (items: ItemOption[]) => added.push(items),
          }),
        ),
    },
    { attachTo: document.body, global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient() }]] } },
  )
  await flushPromises()
  return document.querySelector<HTMLElement>('[role="dialog"]')!
}

async function search(term: string) {
  wrapper!.getComponent(BaseInput).vm.$emit('update:modelValue', term)
  await vi.waitFor(() => expect(document.querySelectorAll('[data-part="result"]').length).toBeGreaterThan(0))
}

const results = () => [...document.querySelectorAll<HTMLElement>('[data-part="result"]')]
const checkbox = (row: HTMLElement) => row.querySelector<HTMLInputElement>('input[type="checkbox"]')!
const button = (text: string) => [...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === text)

describe('AddItemsDialog', () => {
  it('adds the chosen items in the order of the choice', async () => {
    // Stock-Count 08 · case 16
    const dialog = await openDialog()
    expect(dialog.textContent).toContain('Selecione os insumos ativos que entram em Bebidas do Salão.')

    await search('su')
    const rows = results()
    expect(rows[0]!.textContent).toContain('Suco de Laranja 1 L')
    expect(rows[0]!.textContent).toContain('Revenda')
    expect(rows[0]!.textContent).toContain('Bebidas · un')
    checkbox(rows[1]!).click()
    checkbox(rows[0]!).click()
    await flushPromises()

    expect(dialog.textContent).toContain('2 selecionados')
    button('Adicionar 2 insumos')!.click()
    await flushPromises()
    expect(added).toEqual([[ITEM_OPTIONS[1], ITEM_OPTIONS[0]]])
  })

  it('disables an item already in the group', async () => {
    // Stock-Count 08 · case 17
    await openDialog()
    await search('re')

    const present = results().find((row) => row.textContent?.includes('Refrigerante Cola Lata'))!
    expect(checkbox(present).disabled).toBe(true)
    expect(present.textContent).toContain('Já está no grupo')
  })

  it('selects every loaded result that is not in the group yet', async () => {
    // Stock-Count 08 · case 18
    await openDialog()
    await search('ca')

    const all = [...document.querySelectorAll<HTMLElement>('[role="dialog"] label')].find((node) =>
      node.textContent?.includes('Selecionar os 4 resultados'),
    )!
    all.querySelector('input')!.click()
    await flushPromises()

    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('3 selecionados')
    expect(button('Adicionar 3 insumos')!.disabled).toBe(false)
  })

  it('sends the type and the category, and clears them', async () => {
    // Stock-Count 08 · case 19
    await openDialog()
    const searchItems = vi.mocked(stockCountService.searchItems)
    const select = (label: string) => wrapper!.findAllComponents(BaseSelect).find((node) => node.props('label') === label)!

    select('Filtrar por tipo').vm.$emit('update:modelValue', 'resale')
    select('Filtrar por categoria').vm.$emit('update:modelValue', CATEGORIES[0]!.id)
    await vi.waitFor(() =>
      expect(searchItems).toHaveBeenLastCalledWith({ search: '', categoryId: CATEGORIES[0]!.id, type: 'resale' }),
    )

    button('Limpar filtros')!.click()
    await flushPromises()
    expect(select('Filtrar por tipo').props('modelValue')).toBeNull()
    expect(select('Filtrar por categoria').props('modelValue')).toBeNull()
  })

  it('warns when the search has more than 100 results, and when it has none', async () => {
    // Stock-Count 08 · case 20
    vi.mocked(stockCountService.searchItems).mockResolvedValue(page(ITEM_OPTIONS, { total_items: 140, total_pages: 2 }))
    const dialog = await openDialog()
    await search('ca')
    expect(dialog.textContent).toContain('Mostrando os 100 primeiros. Refine a busca.')

    vi.mocked(stockCountService.searchItems).mockResolvedValue(page([]))
    wrapper!.getComponent(BaseInput).vm.$emit('update:modelValue', 'xyz')
    await vi.waitFor(() => expect(dialog.textContent).toContain('Nenhum insumo ativo encontrado.'))
  })

  it('keeps "Adicionar" off with nothing chosen', async () => {
    await openDialog()
    await search('su')

    expect(button('Adicionar 0 insumos')!.disabled).toBe(true)
  })
})
