import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import { ApiError } from '@/shared/api/errors'
import { BaseDateRangePicker, BaseSegmentedControl, BaseSelect, BaseStatCard, BaseTooltipProvider } from '@/shared/components'

import { purchaseService, supplierService } from '../service'
import { purchase } from '../purchase.fixtures'
import type { PurchaseListEntry } from '../types'
import PurchasesView from './PurchasesView.vue'

const ENTRY: PurchaseListEntry = {
  id: '3c2a1b0f-6f0e-4d0a-9c7e-0a1b2c3d4e5f',
  code: 'CP-0042',
  name: 'Compra da semana',
  status: 'placed',
  receiving: false,
  created_at: '2026-12-10T12:00:00.000Z',
  created_by_name: 'Marina',
  updated_at: '2026-12-16T20:40:00.000Z',
  placed_at: '2026-12-16T12:00:00.000Z',
  completed_at: null,
  cancelled_at: null,
  estimated_total: '95.80',
  items_count: 2,
  supplier_names: ['Alvorada'],
  suppliers_count: 1,
  source_list: null,
}

const SUMMARY = { month: '2026-12-01', placed_count: 14, purchased_total: '18450.80', awaiting_receipt_count: 3, draft_count: 2 }
const SUPPLIER = { id: '11111111-1111-4111-8111-111111111111', name: 'Ceasa Central', is_active: true }

const pageOf = (data: PurchaseListEntry[], total = data.length, totalPages = 1) => ({
  data,
  meta: { page: 1, page_size: 20, total_items: total, total_pages: totalPages },
})

let wrapper: VueWrapper | undefined
let router: Router
let list: ReturnType<typeof vi.spyOn>

async function mountView(path = '/compras') {
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/compras', name: 'compras-lista', component: PurchasesView },
      { path: '/compras/nova', name: 'compras-nova', component: { render: () => null } },
      { path: '/compras/listas', name: 'compras-listas', component: { render: () => null } },
      { path: '/compras/fornecedores', name: 'compras-fornecedores', component: { render: () => null } },
      { path: '/compras/:purchaseId', name: 'compras-compra', component: { render: () => null } },
    ],
  })
  await router.push(path)
  const Shell = defineComponent({ setup: () => () => h(BaseTooltipProvider, () => h(RouterView)) })
  wrapper = mount(Shell, {
    attachTo: document.body,
    global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
  })
  await flushPromises()
}

beforeEach(() => {
  list = vi.spyOn(purchaseService, 'listPurchases').mockResolvedValue(pageOf([ENTRY]))
  vi.spyOn(purchaseService, 'getPurchasesSummary').mockResolvedValue(SUMMARY)
  vi.spyOn(supplierService, 'listSupplierOptions').mockResolvedValue({ options: [SUPPLIER], total: 1 })
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.restoreAllMocks()
})

const lastFilters = () =>
  list.mock.calls.at(-1)![0] as {
    tab: string
    status: string
    search: string
    page: number
    period: { preset: string; start: string | null; end: string | null }
    supplierId: string | null
  }

describe('PurchasesView (Purchasing 05 §9.5)', () => {
  it('shows the title, the subtitle and "Nova compra" leading to compras-nova', async () => {
    // case 20
    await mountView()

    expect(wrapper!.get('h1').text()).toBe('Compras')
    expect(wrapper!.text()).toContain('Monte compras, acompanhe as entregas de cada fornecedor e receba no estoque.')
    const button = wrapper!.findAll('button').find((each) => each.text() === 'Nova compra')!
    await button.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('compras-nova')
  })

  it('switches to the drafts tab: writes ?aba, goes to page 1, hides the select and asks status=draft', async () => {
    // case 21
    await mountView('/compras?pagina=2')

    const tab = wrapper!.findAll('[role="radio"], button').find((each) => each.text() === 'Rascunhos')!
    await tab.trigger('click')
    await flushPromises()

    expect(router.currentRoute.value.query).toEqual({ aba: 'rascunhos' })
    expect(lastFilters()).toMatchObject({ tab: 'drafts', page: 1 })
    expect(wrapper!.text()).not.toContain('Todas as situações')
  })

  it('writes ?busca after the debounce and removes it when the search is cleared', async () => {
    // case 22
    await mountView()
    vi.useFakeTimers()

    await wrapper!.get('input[type="search"]').setValue('CP-0042')
    await vi.advanceTimersByTimeAsync(400)
    await flushPromises()
    expect(router.currentRoute.value.query.busca).toBe('CP-0042')
    expect(lastFilters().search).toBe('CP-0042')

    await wrapper!.get('input[type="search"]').setValue('')
    await vi.advanceTimersByTimeAsync(400)
    await flushPromises()
    expect(router.currentRoute.value.query.busca).toBeUndefined()
  })

  it('writes ?situacao when a situation is chosen and goes back to page 1', async () => {
    // case 23
    await mountView('/compras?pagina=2')

    await router.replace({ query: { situacao: 'concluidas' } })
    await flushPromises()

    expect(lastFilters()).toMatchObject({ tab: 'purchases', status: 'completed', page: 1 })
  })

  it('goes back to the last page when the page asked is past the end', async () => {
    // case 24
    list.mockResolvedValue(pageOf([], 25, 2))

    await mountView('/compras?pagina=5')

    expect(router.currentRoute.value.query.pagina).toBe('2')
  })

  it('shows the message of the server when the API answers FORBIDDEN_ROLE', async () => {
    // case 25
    list.mockRejectedValue(new ApiError(403, 'FORBIDDEN_ROLE', 'Operação não autorizada para o seu perfil de acesso.'))

    await mountView()

    expect(wrapper!.text()).toContain('Operação não autorizada para o seu perfil de acesso.')
    expect(wrapper!.text()).toContain('Tentar novamente')
  })
})

describe('PurchasesView, overview (Purchasing 18 §9.1)', () => {
  const DRAFT: PurchaseListEntry = { ...ENTRY, id: '4d3b2c1a-6f0e-4d0a-9c7e-0a1b2c3d4e5f', code: 'CP-0043', name: 'Rascunho da semana', status: 'draft', placed_at: null }
  const button = (label: string) => [...document.body.querySelectorAll('button')].find((node) => node.textContent?.trim() === label) as HTMLButtonElement | undefined

  async function openMenuOf(code: string, item: string) {
    const trigger = document.body.querySelector<HTMLElement>(`button[aria-label="Ações da compra ${code}"]`)!
    trigger.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true }))
    await flushPromises()
    const target = [...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((each) => each.textContent?.includes(item))!
    target.click()
    await flushPromises()
  }

  it('has the buttons "Listas de compra", "Fornecedores" and "Nova compra", each on its route', async () => {
    // case 23
    await mountView()

    for (const [label, name] of [['Listas de compra', 'compras-listas'], ['Fornecedores', 'compras-fornecedores'], ['Nova compra', 'compras-nova']]) {
      await router.push('/compras')
      await wrapper!.findAll('header button').find((each) => each.text() === label)!.trigger('click')
      await flushPromises()
      expect(router.currentRoute.value.name, label).toBe(name)
    }
  })

  it('puts the tabs above the cards and the cards above the list', async () => {
    // case 24
    await mountView()

    const tabs = wrapper!.findComponent(BaseSegmentedControl).element
    const card = wrapper!.findComponent(BaseStatCard).element
    const filters = wrapper!.get('input[type="search"]').element
    const after = (a: Element, b: Element) => Boolean(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING)
    expect(after(tabs, card)).toBe(true)
    expect(after(card, filters)).toBe(true)
    expect(wrapper!.text()).toContain('R$ 18.450,80')
  })

  it('writes ?periodo when a preset is chosen, goes back to page 1 and drops it again with "Todo o período"', async () => {
    // case 25
    await mountView('/compras?pagina=2')
    const periodSelect = () => wrapper!.findAllComponents(BaseSelect)[1]!
    expect(periodSelect().props('options')).toEqual([
      { value: 'todo', label: 'Todo o período' },
      { value: 'hoje', label: 'Hoje' },
      { value: '7-dias', label: 'Últimos 7 dias' },
      { value: 'mes', label: 'Este mês' },
      { value: 'personalizado', label: 'Personalizado' },
    ])
    expect(periodSelect().props('modelValue')).toBe('todo')
    expect(wrapper!.findComponent(BaseDateRangePicker).exists()).toBe(false)

    periodSelect().vm.$emit('update:modelValue', '7-dias')
    await flushPromises()

    expect(router.currentRoute.value.query).toEqual({ periodo: '7-dias' })
    expect(lastFilters()).toMatchObject({ page: 1, period: { preset: '7-dias', start: null, end: null } })
    expect(wrapper!.findComponent(BaseDateRangePicker).exists()).toBe(false)

    periodSelect().vm.$emit('update:modelValue', 'todo')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({})
  })

  it('"Personalizado" shows the calendar; the URL changes only once both days are picked', async () => {
    // case 25b
    await mountView()
    const callsBefore = list.mock.calls.length

    wrapper!.findAllComponents(BaseSelect)[1]!.vm.$emit('update:modelValue', 'personalizado')
    await flushPromises()

    expect(wrapper!.findAllComponents(BaseSelect)[1]!.props('modelValue')).toBe('personalizado')
    const picker = wrapper!.findComponent(BaseDateRangePicker)
    expect(picker.exists()).toBe(true)
    expect(router.currentRoute.value.query).toEqual({})
    expect(list.mock.calls).toHaveLength(callsBefore)

    picker.vm.$emit('update:modelValue', { start: '2026-12-01', end: null })
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({})

    picker.vm.$emit('update:modelValue', { start: '2026-12-01', end: '2026-12-19' })
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ periodo: 'personalizado', de: '2026-12-01', ate: '2026-12-19' })
    expect(lastFilters()).toMatchObject({ page: 1, period: { preset: 'personalizado', start: '2026-12-01', end: '2026-12-19' } })
    expect(wrapper!.findComponent(BaseDateRangePicker).exists()).toBe(true)
  })

  it('opens on "Personalizado" with the days of the URL', async () => {
    // case 25c
    await mountView('/compras?periodo=personalizado&de=2026-12-01&ate=2026-12-19')

    expect(wrapper!.findAllComponents(BaseSelect)[1]!.props('modelValue')).toBe('personalizado')
    expect(wrapper!.findComponent(BaseDateRangePicker).props('modelValue')).toMatchObject({ start: '2026-12-01', end: '2026-12-19' })
  })

  it('writes ?fornecedor and asks supplier_id; the drafts tab hides both filters and asks without them', async () => {
    // case 26
    await mountView()
    const selects = wrapper!.findAllComponents(BaseSelect)
    expect(selects).toHaveLength(3)

    selects[2]!.vm.$emit('update:modelValue', SUPPLIER.id)
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ fornecedor: SUPPLIER.id })
    expect(lastFilters().supplierId).toBe(SUPPLIER.id)

    wrapper!.findComponent(BaseSegmentedControl).vm.$emit('update:modelValue', 'drafts')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ aba: 'rascunhos' })
    expect(lastFilters()).toMatchObject({ tab: 'drafts', supplierId: null, period: { preset: 'todo', start: null, end: null } })
    expect(wrapper!.findComponent(BaseDateRangePicker).exists()).toBe(false)
    expect(wrapper!.findAllComponents(BaseSelect)).toHaveLength(0)
  })

  it('"Limpar filtros" clears the search, the situation, the period and the supplier', async () => {
    // case 27
    list.mockResolvedValue(pageOf([]))
    await mountView(`/compras?busca=pao&situacao=feitas&periodo=personalizado&de=2026-12-01&ate=2026-12-19&fornecedor=${SUPPLIER.id}`)

    await wrapper!.findAll('button').find((each) => each.text() === 'Limpar filtros')!.trigger('click')
    await flushPromises()

    expect(router.currentRoute.value.query).toEqual({})
    expect(lastFilters()).toMatchObject({ search: '', status: 'all', period: { preset: 'todo', start: null, end: null }, supplierId: null })
  })

  it('discards a draft from the menu: dialog, DELETE, notice and a new read of the list and of the cards', async () => {
    // case 28
    list.mockResolvedValue(pageOf([DRAFT]))
    const discard = vi.spyOn(purchaseService, 'discardPurchase').mockResolvedValue()
    await mountView()
    const reads = list.mock.calls.length
    const cardReads = vi.mocked(purchaseService.getPurchasesSummary).mock.calls.length

    await openMenuOf('CP-0043', 'Descartar rascunho')
    expect(document.body.textContent).toContain('O rascunho Rascunho da semana (CP-0043) será apagado. O código não volta.')
    expect(discard).not.toHaveBeenCalled()
    button('Descartar rascunho')!.click()
    await flushPromises()

    expect(discard).toHaveBeenCalledWith(DRAFT.id)
    expect(document.body.textContent).toContain('Rascunho descartado.')
    expect(list.mock.calls.length).toBeGreaterThan(reads)
    expect(vi.mocked(purchaseService.getPurchasesSummary).mock.calls.length).toBeGreaterThan(cardReads)
  })

  it('cancels a purchase from the menu with the reason and announces "Compra cancelada."', async () => {
    // case 29
    const cancel = vi.spyOn(purchaseService, 'cancelPurchase').mockResolvedValue({ ...purchase(), status: 'cancelled' })
    await mountView()

    await openMenuOf('CP-0042', 'Cancelar compra')
    expect(document.body.textContent).toContain('Cancelar a compra CP-0042?')
    const reason = document.body.querySelector<HTMLTextAreaElement>('textarea[name="reason"]')!
    reason.value = 'Fornecedor não entrega mais'
    reason.dispatchEvent(new Event('input', { bubbles: true }))
    await flushPromises()
    ;[...document.body.querySelectorAll('[role="dialog"] button')].find((node) => node.textContent?.trim() === 'Cancelar compra')!.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    await flushPromises()

    expect(cancel).toHaveBeenCalledWith(ENTRY.id, 'Fornecedor não entrega mais')
    expect(document.body.textContent).toContain('Compra cancelada.')
  })

  it('PURCHASE_NOT_DRAFT on a discard: notice "Esta compra já foi feita." and a new read of the list', async () => {
    // case 30
    list.mockResolvedValue(pageOf([DRAFT]))
    vi.spyOn(purchaseService, 'discardPurchase').mockRejectedValue(new ApiError(409, 'PURCHASE_NOT_DRAFT', 'A compra não é mais um rascunho.'))
    await mountView()
    const reads = list.mock.calls.length

    await openMenuOf('CP-0043', 'Descartar rascunho')
    button('Descartar rascunho')!.click()
    await flushPromises()

    expect(document.body.textContent).toContain('Esta compra já foi feita.')
    expect(list.mock.calls.length).toBeGreaterThan(reads)
  })
})
