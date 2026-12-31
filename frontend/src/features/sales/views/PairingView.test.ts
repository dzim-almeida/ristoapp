import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router, type RouteRecordRaw } from 'vue-router'

import { ApiError } from '@/shared/api/errors'
import { BaseSelect, BaseCombobox, BaseTooltipProvider } from '@/shared/components'

import { NEW_POSTING_ROUTE_NAME, PAIRING_ROUTE_NAME, REVIEW_ROUTE_NAME } from '../constants'
import { importResult, ITEM_CHOPP, linkOf, pairingProduct, pairingProducts, PRODUCT_OPTIONS, RECIPE_CALABRESA } from '../fixtures'
import { salesService } from '../service'
import { usePostingDraftStore } from '../store'
import type { PairingProduct } from '../types'
import { computeCounts, computeCoverage } from '../utils'
import PairingView from './PairingView.vue'

let router: Router
let wrapper: VueWrapper | undefined

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

const stub = { render: () => null }

async function mountView({ draft = true, review = false } = {}) {
  if (draft) usePostingDraftStore().setImport(importResult(), new File(['x'], 'curva.csv'))
  const routes: RouteRecordRaw[] = [
    { path: '/vendas/novo', name: NEW_POSTING_ROUTE_NAME, component: stub },
    { path: '/vendas/novo/pareamento', name: PAIRING_ROUTE_NAME, component: stub },
  ]
  if (review) routes.push({ path: '/vendas/novo/conferencia', name: REVIEW_ROUTE_NAME, component: stub })
  router = createRouter({ history: createMemoryHistory(), routes })
  await router.push('/vendas/novo/pareamento')
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(PairingView)) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  await flushPromises()
  return wrapper
}

function resolved(products: PairingProduct[]) {
  return { products, coverage: computeCoverage(products), counts: computeCounts(products) }
}

const rowOf = (name: string) => wrapper!.findAll('tbody tr').find((row) => row.text().includes(name))!
const button = (text: string) => wrapper!.findAll('button').find((node) => node.text() === text)
const situationSelect = () => wrapper!.findAllComponents(BaseSelect).find((select) => select.props('label') === 'Situação')!
const situations = () => situationSelect().props('options').map((option: { label: string }) => option.label)

beforeEach(() => {
  setActivePinia(createPinia())
  vi.spyOn(salesService, 'resolveProducts').mockResolvedValue(resolved(pairingProducts()))
  vi.spyOn(salesService, 'searchProductOptions').mockResolvedValue(PRODUCT_OPTIONS)
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('PairingView', () => {
  it('sends a reload without the upload back to it', async () => {
    // Sales 12 · case 12
    await mountView({ draft: false })

    expect(router.currentRoute.value.name).toBe(NEW_POSTING_ROUTE_NAME)
    expect(salesService.resolveProducts).not.toHaveBeenCalled()
  })

  it('resolves the uploaded rows once and shows the coverage', async () => {
    await mountView()

    expect(salesService.resolveProducts).toHaveBeenCalledWith([
      { code: '001577', name: 'Pizza Margherita G', quantity: '42.000', unit_price: '69.90', revenue: '2935.80' },
      { code: '000210', name: 'Refrigerante lata', quantity: '120.000', unit_price: '6.50', revenue: '780.00' },
      { code: '000999', name: '(Pizza grande)', quantity: '42.000', unit_price: '0.01', revenue: '0.42' },
    ])
    expect(wrapper!.get('h1').text()).toBe('Pareamento dos Produtos')
    expect(wrapper!.get('[data-part="step-count"]').text()).toBe('Etapa 2 de 4')
    expect(wrapper!.get('[data-part="coverage-main"]').text()).toBe('84%')
    expect(wrapper!.get('[data-part="coverage-pending"]').text()).toBe('5')
  })

  it('links a row on the spot: it moves to the linked ones and the coverage goes up, without resolving again', async () => {
    // Sales 12 · case 13
    const calabresa = pairingProducts()[3]!
    vi.spyOn(salesService, 'saveLink').mockResolvedValue(linkOf(calabresa, { recipe: RECIPE_CALABRESA }))
    await mountView()

    const accepted = rowOf('CALABRESA G').findAll('button').find((node) => node.text() === 'Aceitar')!
    await accepted.trigger('click')
    await flushPromises()

    expect(salesService.saveLink).toHaveBeenLastCalledWith({ code: '774', name: 'CALABRESA G', target_kind: 'recipe', recipe_id: RECIPE_CALABRESA.id })
    expect(situations()).toContain('Ligados (2)')
    expect(wrapper!.get('[data-part="coverage-main"]').text()).toBe('93%')
    expect(salesService.resolveProducts).toHaveBeenCalledTimes(1)
  })

  it('keeps the row and shows LINK_TARGET_INVALID under its field', async () => {
    // Sales 12 · case 14
    vi.spyOn(salesService, 'saveLink').mockRejectedValue(
      new ApiError(422, 'LINK_TARGET_INVALID', 'O item de revenda precisa estar em unidades (un).', { item_id: 'O item de revenda precisa estar em unidades (un).' }),
    )
    await mountView()

    const combobox = await openPicker('CHOPP BRAHMA')
    combobox.vm.$emit('update:modelValue', combobox.props('options')[1])
    await flushPromises()

    expect(rowOf('CHOPP BRAHMA').get('[data-part="row-error"]').text()).toBe('O item de revenda precisa estar em unidades (un).')
    expect(situations()).toContain('A ligar (5)')
  })

  it('undoes a link back to the pending row with its suggestion', async () => {
    // Sales 12 · case 15
    const products = pairingProducts()
    const nhoque = { ...products[0]!, status: 'linked' as const, link: linkOf(products[0]!, { recipe: { id: products[0]!.suggestion!.recipe!.id, code: 'REC-063', name: 'Nhoque', is_active: true } }) }
    vi.mocked(salesService.resolveProducts).mockResolvedValue(resolved([nhoque, ...products.slice(1)]))
    const remove = vi.spyOn(salesService, 'deleteLink').mockResolvedValue()
    await mountView()

    situationSelect().vm.$emit('update:modelValue', 'linked')
    await flushPromises()
    await rowOf('NHOQUE').findAll('button').find((node) => node.text() === 'Desfazer')!.trigger('click')
    await flushPromises()

    expect(remove).toHaveBeenCalledWith(nhoque.link.id)
    expect(usePostingDraftStore().pairing!.find((item) => item.key === nhoque.key)!.status).toBe('suggested')
    expect(situations()).toContain('A ligar (5)')
  })

  it('continues only without pending products', async () => {
    // Sales 12 · case 16
    await mountView({ review: true })
    expect(wrapper!.get('[data-part="pending-text"]').text()).toBe('Ligue ou ignore os 5 produtos pendentes para continuar.')
    expect(button('Continuar para a conferência')!.attributes('disabled')).toBeDefined()
    wrapper!.unmount()

    const done = pairingProducts().map((product) => ({ ...product, status: 'ignored' as const, link: linkOf(product, { target_kind: 'ignore' }) }))
    vi.mocked(salesService.resolveProducts).mockResolvedValue(resolved(done))
    await mountView({ review: true })
    expect(wrapper!.get('[data-part="pending-text"]').text()).toBe('Tudo pareado. Você pode continuar.')
    await button('Continuar para a conferência')!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(REVIEW_ROUTE_NAME)
  })

  it('marks an item as resale and links it', async () => {
    // Sales 12 · case 17
    const chopp = pairingProducts()[4]!
    vi.spyOn(salesService, 'saveLink').mockResolvedValue(linkOf(chopp, { target_kind: 'resale_item', item: ITEM_CHOPP }))
    await mountView()

    const combobox = await openPicker('CHOPP BRAHMA')
    combobox.vm.$emit('update:modelValue', combobox.props('options')[2])
    await flushPromises()
    await wrapper!.get('tbody tr[data-part="expanded"]').findAll('button').find((node) => node.text() === 'Marcar como item de revenda e ligar')!.trigger('click')
    await flushPromises()

    expect(salesService.saveLink).toHaveBeenCalledWith({
      code: '001038',
      name: 'CHOPP BRAHMA HAPPY HOUR',
      target_kind: 'resale_item',
      item_id: ITEM_CHOPP.id,
      mark_as_resale: true,
    })
    situationSelect().vm.$emit('update:modelValue', 'linked')
    await flushPromises()
    expect(rowOf('CHOPP BRAHMA').get('[data-part="target"]').text()).toBe('Revenda · Chopp Brahma')
  })

  it('applies every high-confidence suggestion at once', async () => {
    const all = pairingProducts().map((product) => (product.suggestion?.confidence === 'high' ? { ...product, status: 'linked' as const } : product))
    vi.spyOn(salesService, 'acceptSuggestions').mockResolvedValue({ applied: 3, result: resolved(all) })
    await mountView()

    await button('Aceitar todas as sugestões (3)')!.trigger('click')
    await flushPromises()

    expect(situations()).toContain('A ligar (2)')
    expect(button('Aceitar todas as sugestões (3)')).toBeUndefined()
  })

  it('stays on a failed resolve with "Tentar novamente"', async () => {
    vi.mocked(salesService.resolveProducts).mockRejectedValueOnce(new Error('rede')).mockResolvedValueOnce(resolved([pairingProduct()]))
    await mountView()

    expect(wrapper!.text()).toContain('Não foi possível carregar os produtos.')
    await button('Tentar novamente')!.trigger('click')
    await flushPromises()
    expect(wrapper!.findAll('tbody tr').length).toBeGreaterThan(0)
  })

  it('ignores the selected products after the confirmation, in one call', async () => {
    // Sales 17 · case 13
    const products = pairingProducts()
    const after = products.map((product) =>
      ['1038', '2093'].includes(product.key) ? { ...product, status: 'ignored' as const, suggestion: null, link: linkOf(product, { target_kind: 'ignore' }) } : product,
    )
    const call = vi.spyOn(salesService, 'ignoreProducts').mockResolvedValue({ applied: 2, result: resolved(after) })
    await mountView()

    await check(rowOf('CHOPP'))
    await check(rowOf('MORANGO'))
    await button('Ignorar selecionados')!.trigger('click')
    await flushPromises()

    const dialog = document.querySelector<HTMLElement>('[role="alertdialog"]')!
    expect(dialog.textContent).toContain('Ignorar 2 produtos?')
    expect(dialog.textContent).toContain('Eles não entram na comparação, neste e nos próximos lançamentos.')
    expect(dialog.textContent).toContain('O faturamento com ficha ou revenda continua em')
    expect(dialog.textContent).toContain('Você pode desfazer cada um em “Ignorados”.')
    expect(dialog.textContent).not.toContain('sugestão de ligação')
    dialogButton('Ignorar selecionados').click()
    await flushPromises()

    expect(call).toHaveBeenCalledTimes(1)
    expect(call.mock.calls[0]![1].sort()).toEqual(['001038', '2093'])
    expect(situations()).toContain('A ligar (3)')
    expect(situations()).toContain('Ignorados (3)')
    expect(document.querySelector('[role="alertdialog"]')).toBeNull()
  })

  it('speaks of one product in the singular', async () => {
    // Code review of Sales 17: "Eles não vão" for a single product
    await mountView()

    await check(rowOf('CHOPP'))
    await button('Ignorar selecionados')!.trigger('click')
    await flushPromises()

    const dialog = document.querySelector<HTMLElement>('[role="alertdialog"]')!
    expect(dialog.textContent).toContain('Ignorar 1 produto?')
    // Sales 21 · case 19
    expect(dialog.textContent).toContain('Ele não entra na comparação, neste e nos próximos lançamentos.')
    expect(dialog.textContent).toContain('Você pode desfazer em “Ignorados”.')
  })

  it('warns about the suggestions and keeps everything on a failed "Ignorar restantes"', async () => {
    // Sales 17 · case 14
    vi.spyOn(salesService, 'ignoreProducts').mockRejectedValue(new ApiError(500, 'INTERNAL_ERROR', 'Tente de novo.'))
    await mountView()

    await button('Ignorar restantes (5)')!.trigger('click')
    await flushPromises()
    const dialog = document.querySelector<HTMLElement>('[role="alertdialog"]')!
    expect(dialog.textContent).toContain('Ignorar os 5 produtos restantes?')
    expect(dialog.textContent).toContain('3 têm sugestão de ligação, que deixa de valer.')
    dialogButton('Ignorar restantes').click()
    await flushPromises()

    expect(wrapper!.text()).toContain('Nenhum produto foi ignorado. Tente de novo.')
    expect(situations()).toContain('A ligar (5)')
  })

  it('brings the suggestion back when undoing a link the server sent without it', async () => {
    // Sales 17 · case 15
    const products = pairingProducts()
    const nhoque = { ...products[0]!, status: 'linked' as const, suggestion: null, link: linkOf(products[0]!, { recipe: { ...RECIPE_CALABRESA, code: 'REC-063', name: 'Nhoque' } }) }
    vi.mocked(salesService.resolveProducts)
      .mockResolvedValueOnce(resolved([nhoque, ...products.slice(1)]))
      .mockResolvedValueOnce(resolved([products[0]!]))
    vi.spyOn(salesService, 'deleteLink').mockResolvedValue()
    usePostingDraftStore().setImport(
      importResult({ rows: [{ line: 2, code: nhoque.code, key: nhoque.key, name: nhoque.name, quantity: '4.000', unit_price: null, total: null, revenue: null, unread_value: null }] }),
      new File(['x'], 'curva.csv'),
    )
    await mountView({ draft: false })

    situationSelect().vm.$emit('update:modelValue', 'linked')
    await flushPromises()
    await rowOf('NHOQUE').findAll('button').find((node) => node.text() === 'Desfazer')!.trigger('click')
    await flushPromises()
    situationSelect().vm.$emit('update:modelValue', 'pending')
    await flushPromises()

    expect(rowOf('NHOQUE').get('[data-part="suggestion"]').text()).toContain('Ficha · Nhoque ao Molho Bolonhesa · REC-063')
    expect(rowOf('NHOQUE').findAll('button').some((node) => node.text() === 'Aceitar')).toBe(true)
  })

  it('undoes the selected links after the confirmation, and they come back with their suggestion', async () => {
    // Sales 19 · case 09
    const products = pairingProducts()
    const after = products.map((product) => (product.key === '1577' ? { ...product, status: 'suggested' as const, link: null, suggestion: products[3]!.suggestion } : product))
    const call = vi.spyOn(salesService, 'undoLinks').mockResolvedValue({ applied: 1, result: resolved(after) })
    await mountView()
    situationSelect().vm.$emit('update:modelValue', 'linked')
    await flushPromises()

    await check(rowOf('PIZZA MARGHERITA'))
    await button('Desfazer selecionados')!.trigger('click')
    await flushPromises()
    const dialog = document.querySelector<HTMLElement>('[role="alertdialog"]')!
    expect(dialog.textContent).toContain('Desfazer 1 ligação?')
    // One product: the singular, as the ignore batch (code review of Sales 17)
    expect(dialog.textContent).toContain('O produto volta a “A ligar”, com a sugestão do sistema.')
    expect(dialog.textContent).toContain('Até ser ligado de novo, fica fora do consumo esperado.')
    dialogButton('Desfazer selecionados').click()
    await flushPromises()

    expect(call).toHaveBeenCalledTimes(1)
    expect(call.mock.calls[0]![1]).toEqual(['1577'])
    expect(situations()).toContain('Ligados (0)')
    expect(document.querySelector('[role="alertdialog"]')).toBeNull()
  })

  it('keeps everything on a failed undo batch', async () => {
    // Sales 19 · case 10
    vi.spyOn(salesService, 'undoLinks').mockRejectedValue(new ApiError(500, 'INTERNAL_ERROR', 'Tente de novo.'))
    await mountView()
    situationSelect().vm.$emit('update:modelValue', 'ignored')
    await flushPromises()

    await check(rowOf('RISOTTO'))
    await button('Desfazer selecionados')!.trigger('click')
    await flushPromises()
    dialogButton('Desfazer selecionados').click()
    await flushPromises()

    expect(wrapper!.text()).toContain('Nenhuma ligação foi desfeita. Tente de novo.')
    expect(situations()).toContain('Ignorados (1)')
  })
})

async function check(row: ReturnType<typeof rowOf>) {
  const box = row.get('input[type="checkbox"]')
  ;(box.element as HTMLInputElement).checked = true
  await box.trigger('change')
  await flushPromises()
}

const dialogButton = (text: string) =>
  [...document.querySelectorAll<HTMLButtonElement>('[role="alertdialog"] button')].find((node) => node.textContent?.trim() === text)!

/** "Escolher" on a row opens the picker under it (Sales 19); the combobox of that band. */
async function openPicker(name: string) {
  await rowOf(name).findAll('button').find((node) => node.text() === 'Escolher')!.trigger('click')
  await flushPromises()
  return wrapper!.get('tbody tr[data-part="expanded"]').findComponent(BaseCombobox)
}

