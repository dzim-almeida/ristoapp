import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { AxiosError, AxiosHeaders } from 'axios'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { SHORTFALLS_ROUTE_NAME } from '../constants'
import { OVERDUE_STATUS, POSTINGS, postingsPage, SUMMARY } from '../fixtures'
import { salesService } from '../service'
import SalesView from './SalesView.vue'

let router: Router
let wrapper: VueWrapper | undefined

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

async function mountView(path = '/vendas', { shortfalls = false } = {}) {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Carlos André', email: 'carlos@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'admin' },
  })
  // Only /vendas: the routes of the next specs (upload, posting, shortfalls) do not exist yet
  const stub = { render: () => null }
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/vendas', name: 'vendas', component: stub },
      ...(shortfalls ? [{ path: '/vendas/divergencias', name: SHORTFALLS_ROUTE_NAME, component: stub }] : []),
    ],
  })
  await router.push(path)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(SalesView)) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  await flushPromises()
  return wrapper
}

const select = (label: string) => wrapper!.findAllComponents(BaseSelect).find((component) => component.props('label') === label)!

beforeEach(() => {
  setActivePinia(createPinia())
  vi.spyOn(salesService, 'getPostingsSummary').mockResolvedValue(SUMMARY)
  vi.spyOn(salesService, 'getStatus').mockResolvedValue(OVERDUE_STATUS)
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('SalesView', () => {
  it('renders the header, reminder, cards, table and guidance', async () => {
    // Sales 10 · case 11
    const list = vi.spyOn(salesService, 'listPostings').mockResolvedValue(postingsPage(POSTINGS, { total_items: 24, total_pages: 2 }))
    await mountView()

    expect(wrapper!.get('h1').text()).toBe('Vendas')
    expect(wrapper!.get('[data-part="module"]').text()).toBe('Módulo de vendas')
    expect(wrapper!.text()).toContain('Lance as vendas do caixa e acompanhe a baixa de estoque dos insumos.')
    expect(wrapper!.text()).toContain('Ritmo: Semanal')
    expect(wrapper!.get('[data-part="reminder-title"]').text()).toBe('Última venda lançada há 10 dias')
    expect(wrapper!.get('[data-part="summary"]').text()).toContain('R$ 18.432,50')
    expect(wrapper!.get('[data-part="range"]').text()).toMatch(/^Exibindo 1 a \d+ de 24 lançamentos$/)
    expect(wrapper!.findAll('tbody tr')).toHaveLength(5)
    expect(wrapper!.get('[data-part="guidance"]').text()).toContain('Como estornar um lançamento?')
    expect(list).toHaveBeenCalledWith({ search: '', status: null, source: null, confirmedFrom: null, page: 1 })
    expect(salesService.getPostingsSummary).toHaveBeenCalledWith(null)
  })

  it('puts the open shortfalls and their action above the cards, only when there are some', async () => {
    // User review 2026-11-23: the card alone hid the action
    vi.spyOn(salesService, 'listPostings').mockResolvedValue(postingsPage(POSTINGS))
    await mountView('/vendas', { shortfalls: true })

    const notice = wrapper!.get('[data-part="shortfalls-notice"]')
    expect(notice.text()).toContain('7 insumos com divergência em 3 lançamentos')
    expect(notice.element.compareDocumentPosition(wrapper!.get('[data-part="summary"]').element) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
    wrapper!.unmount()

    vi.mocked(salesService.getPostingsSummary).mockResolvedValue({ ...SUMMARY, open_shortfall_items: 0, open_shortfall_postings: 0 })
    await mountView('/vendas', { shortfalls: true })
    expect(wrapper!.find('[data-part="shortfalls-notice"]').exists()).toBe(false)
  })

  it('filters by status from page 1, writes the URL and clears the filters', async () => {
    // Sales 10 · case 11
    const list = vi.spyOn(salesService, 'listPostings').mockResolvedValue(postingsPage([]))
    await mountView('/vendas?pagina=2&periodo=mes')
    expect(list.mock.calls[0]![0].confirmedFrom).toMatch(/^\d{4}-\d{2}-01T00:00:00\.000Z$/)

    select('Filtrar por situação').vm.$emit('update:modelValue', 'reversed')
    await flushPromises()

    expect(router.currentRoute.value.query).toEqual({ situacao: 'estornado', periodo: 'mes' })
    expect(list.mock.calls.at(-1)![0]).toMatchObject({ status: 'reversed', page: 1 })
    expect(wrapper!.text()).toContain('Nenhum lançamento encontrado com esses filtros.')

    await wrapper!.findAll('button').find((button) => button.text() === 'Limpar filtros')!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({})
    expect(list.mock.calls.at(-1)![0]).toEqual({ search: '', status: null, source: null, confirmedFrom: null, page: 1 })
  })

  it('renders lines and the shortfalls card without links when the child routes are missing', async () => {
    // Sales 10 · case 12
    vi.spyOn(salesService, 'listPostings').mockResolvedValue(postingsPage(POSTINGS))
    await mountView()

    expect(wrapper!.find('[data-part="posting-link"]').exists()).toBe(false)
    expect(wrapper!.find('[data-part="shortfalls-link"]').exists()).toBe(false)
    expect(wrapper!.findAll('button').some((button) => button.text() === 'Novo Lançamento')).toBe(false)
    expect(wrapper!.get('[data-part="summary"]').text()).toContain('7 insumos')
  })

  it('saves the rhythm, closes the dialog and says so; an error keeps it open', async () => {
    // Sales 10 · case 10
    vi.spyOn(salesService, 'listPostings').mockResolvedValue(postingsPage(POSTINGS))
    const headers = new AxiosHeaders()
    const update = vi
      .spyOn(salesService, 'updateSettings')
      .mockRejectedValueOnce(new AxiosError('x', 'ERR', undefined, undefined, { status: 500, statusText: '', headers, config: { headers }, data: {} }))
      .mockResolvedValueOnce({ rhythm: 'monthly' })
    await mountView()

    await wrapper!.findAll('button').find((button) => button.text() === 'Ritmo: Semanal')!.trigger('click')
    await flushPromises()
    const dialog = () => document.querySelector<HTMLElement>('[role="dialog"]')
    ;[...dialog()!.querySelectorAll<HTMLElement>('[role="radio"]')][2]!.click()
    await flushPromises()
    const save = () => [...dialog()!.querySelectorAll('button')].find((node) => node.textContent?.trim() === 'Salvar ritmo')!
    save().click()
    await flushPromises()

    expect(update).toHaveBeenLastCalledWith('monthly')
    expect(dialog()!.textContent).toContain('Não foi possível salvar o ritmo.')

    vi.mocked(salesService.getStatus).mockResolvedValue({ ...OVERDUE_STATUS, rhythm: 'monthly' })
    save().click()
    await flushPromises()

    expect(dialog()).toBeNull()
    expect(wrapper!.text()).toContain('Ritmo atualizado.')
    expect(wrapper!.text()).toContain('Ritmo: Mensal')
  })

  it('reads the saved rhythm when the status fails', async () => {
    // Code review of Sales 10: the button showed "Semanal" (the default) without the status
    vi.mocked(salesService.getStatus).mockRejectedValue(new Error('Network Error'))
    const settings = vi.spyOn(salesService, 'getSettings').mockResolvedValue({ rhythm: 'daily' })
    vi.spyOn(salesService, 'listPostings').mockResolvedValue(postingsPage(POSTINGS))
    await mountView()

    expect(settings).toHaveBeenCalledTimes(1)
    expect(wrapper!.text()).toContain('Ritmo: Diário')
  })
})
