import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { ApiError } from '@/shared/api/errors'

import { MANUAL_OPTIONS, manualLine } from '../fixtures'
import { salesService } from '../service'
import type { ManualLine } from '../types'
import ProductSearch from './ProductSearch.vue'

let wrapper: VueWrapper | undefined

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

beforeEach(() => {
  vi.spyOn(salesService, 'searchProductOptions').mockResolvedValue(MANUAL_OPTIONS)
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.restoreAllMocks()
})

async function mountSearch(lines: ManualLine[] = []) {
  wrapper = mount(ProductSearch, {
    props: { lines },
    attachTo: document.body,
    global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
  })
  await flushPromises()
  return wrapper
}

/** Types the term and waits for the 300 ms of the debounce. */
async function type(term: string) {
  vi.useFakeTimers()
  await wrapper!.get('input').setValue(term)
  await vi.advanceTimersByTimeAsync(350)
  vi.useRealTimers()
  await flushPromises()
}

const options = () => [...document.querySelectorAll<HTMLElement>('[role="option"]')]
const option = (name: string) => options().find((node) => node.textContent?.includes(name))!

describe('ProductSearch', () => {
  it('shows the three groups of the frame, the first with "Enter para adicionar"', async () => {
    // Sales 13 · case 05
    await mountSearch()
    await type('ca')

    expect(salesService.searchProductOptions).toHaveBeenLastCalledWith('ca')
    expect(wrapper!.get('label').text()).toBe('Pesquisar pratos e itens de revenda')
    const headers = [...document.querySelectorAll('[role="group"]')].map((group) => group.firstElementChild?.textContent?.trim())
    expect(headers).toEqual(['Pratos', 'Itens de revenda', 'Insumos que ainda não são de revenda'])
    expect(option('Camarão').textContent).toContain('REC-051 · Frutos do mar')
    expect(option('Camarão').querySelector('[data-part="enter-hint"]')?.textContent?.trim()).toBe('Enter para adicionar')
    expect(option('Cachaça').textContent).toContain('Insumo · Bebidas')
    expect(option('Caldo de cana').textContent).toContain('Insumo · Bebidas · não marcado como revenda')
    expect(option('Caldo de cana').querySelector('[data-part="mark"]')?.textContent?.trim()).toBe('Marcar como revenda e adicionar')
  })

  it('a term shorter than two letters lists the first options', async () => {
    await mountSearch()
    await type('c')
    expect(salesService.searchProductOptions).toHaveBeenLastCalledWith('')
  })

  it('disables an option already added, with "Já adicionado"', async () => {
    // Sales 13 · case 06
    await mountSearch([manualLine()])
    await type('ca')

    const added = option('Pizza de Calabresa G')
    expect(added.getAttribute('aria-disabled')).toBe('true')
    expect(added.querySelector('[data-part="added"]')?.textContent).toContain('Já adicionado')
    added.click()
    await flushPromises()
    expect(wrapper!.emitted('add')).toBeUndefined()
  })

  it('Enter on a dish asks to add it and clears the search', async () => {
    // Sales 13 · case 07 (the focus on the new line: ManualEntryPanel.test.ts)
    await mountSearch()
    await type('ca')

    // The first option is the active one: Enter adds it
    expect(option('Camarão').hasAttribute('data-highlighted')).toBe(true)
    await wrapper!.get('input').trigger('keydown', { key: 'Enter' })
    await flushPromises()

    expect(wrapper!.emitted('add')?.[0]).toEqual([
      { group: 'recipe', id: MANUAL_OPTIONS.recipes[0]!.id, name: 'Camarão à Moda da Casa (2 pessoas)', subtitle: 'REC-051 · Frutos do mar', markable: false },
    ])
    expect((wrapper!.get('input').element as HTMLInputElement).value).toBe('')
  })

  it('shows the marking error under the field', async () => {
    // Sales 13 · case 08 (the marking itself: ManualEntryPanel.test.ts)
    wrapper = mount(ProductSearch, {
      props: { lines: [], error: 'Só insumos comprados ativos em unidades (un) podem ser itens de revenda.' },
      global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient() }]] },
    })
    await flushPromises()
    expect(wrapper.get('[data-part="mark-error"]').text()).toBe('Só insumos comprados ativos em unidades (un) podem ser itens de revenda.')
  })

  it('offers "Tentar novamente" after a network error, and says when nothing was found', async () => {
    // Sales 13 · case 09
    vi.mocked(salesService.searchProductOptions).mockRejectedValue(new ApiError(503, 'SERVICE_UNAVAILABLE', 'Indisponível'))
    await mountSearch()
    await type('ca')

    const status = document.querySelector('[data-part="status"]')!
    expect(status.textContent).toContain('Não foi possível pesquisar.')
    vi.mocked(salesService.searchProductOptions).mockResolvedValue({ recipes: [], resale_items: [], unmarked_items: [] })
    ;[...status.querySelectorAll('button')].find((node) => node.textContent?.includes('Tentar novamente'))!.click()
    await flushPromises()

    expect(document.querySelector('[data-part="status"]')).toBeNull()
    expect(document.querySelector('[role="listbox"]')?.textContent).toContain('Nenhum resultado para "ca".')
  })
})
