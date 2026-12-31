import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { AxiosError, AxiosHeaders } from 'axios'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { POSTING_ROUTE_NAME } from '../constants'
import { OVERDUE_STATUS, postingDetail, POSTINGS, postingsPage, SUMMARY } from '../fixtures'
import { salesService } from '../service'
import SalesView from './SalesView.vue'

let router: Router
let wrapper: VueWrapper | undefined

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

async function mountView(path = '/vendas', { postingRoute = false } = {}) {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Carlos André', email: 'carlos@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'admin' },
  })
  // Only /vendas: the routes of the next specs (upload, posting) do not exist yet
  const stub = { render: () => null }
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/vendas', name: 'vendas', component: stub },
      ...(postingRoute ? [{ path: '/vendas/:postingId', name: POSTING_ROUTE_NAME, component: stub }] : []),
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
    expect(wrapper!.find('[data-part="module"]').exists()).toBe(false)
    // Sales 21 · case 15
    expect(wrapper!.text()).toContain(
      'Lance as vendas do caixa. Elas não baixam o estoque: a contagem compara o consumo real com o esperado por elas.',
    )
    expect(wrapper!.text()).not.toContain('divergência')
    expect(wrapper!.text()).toContain('Ritmo: Semanal')
    expect(wrapper!.get('[data-part="reminder-title"]').text()).toBe('Última venda lançada há 10 dias')
    expect(wrapper!.get('[data-part="summary"]').text()).toContain('R$ 18.432,50')
    expect(wrapper!.get('[data-part="range"]').text()).toMatch(/^Exibindo 1 a \d+ de 24 lançamentos$/)
    expect(wrapper!.findAll('tbody tr')).toHaveLength(5)
    expect(wrapper!.get('[data-part="guidance"]').text()).toContain('Cancelar um lançamento pede só a justificativa: o estoque não muda.')
    expect(list).toHaveBeenCalledWith({ search: '', status: null, source: null, confirmedFrom: null, page: 1 })
    expect(salesService.getPostingsSummary).toHaveBeenCalledWith(null)
  })

  it('says the shortfalls are gone when an old link lands here, and clears the query', async () => {
    // Sales 21 · case 16
    vi.spyOn(salesService, 'listPostings').mockResolvedValue(postingsPage(POSTINGS))
    await mountView('/vendas?aviso=divergencias')

    expect(wrapper!.get('[data-part="shortfalls-gone"]').text()).toBe(
      'As divergências não existem mais: as vendas só comparam com a contagem.',
    )
    expect(router.currentRoute.value.query).toEqual({})
  })

  it('cancels a confirmed posting from the row menu and says the stock did not change', async () => {
    // Sales 21 · D2 and §7
    vi.spyOn(salesService, 'listPostings').mockResolvedValue(postingsPage(POSTINGS))
    const reverse = vi.spyOn(salesService, 'reversePosting').mockResolvedValue(postingDetail({ status: 'reversed' }))
    await mountView('/vendas', { postingRoute: true })

    await wrapper!.findAll('tbody tr')[0]!.get('button[aria-label^="Ações para"]').trigger('keydown', { key: 'Enter' })
    await flushPromises()
    ;[...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((item) => item.textContent?.includes('Cancelar'))!.click()
    await flushPromises()

    const dialog = document.querySelector('[role="dialog"]')!
    expect(dialog.textContent).toContain('Cancelar o lançamento VD-2026-007?')
    expect(dialog.textContent).toContain('Vendas de 03/11 a 09/11/2026 · 48 insumos')
    const reason = dialog.querySelector<HTMLInputElement>('input[name="reason"]')!
    reason.value = 'Arquivo do caixa de outra semana'
    reason.dispatchEvent(new Event('input'))
    await flushPromises()
    dialog.querySelector<HTMLButtonElement>('[data-part="confirm-reversal"]')!.click()
    await flushPromises()

    expect(reverse).toHaveBeenCalledWith(POSTINGS[0]!.id, { reason: 'Arquivo do caixa de outra semana' })
    expect(wrapper!.get('[data-part="notice"]').text()).toBe('Lançamento VD-2026-007 cancelado. O estoque não mudou.')
  })

  it('filters by status from page 1, writes the URL and clears the filters', async () => {
    // Sales 10 · case 11
    const list = vi.spyOn(salesService, 'listPostings').mockResolvedValue(postingsPage([]))
    await mountView('/vendas?pagina=2&periodo=mes')
    expect(list.mock.calls[0]![0].confirmedFrom).toMatch(/^\d{4}-\d{2}-01T00:00:00\.000Z$/)

    select('Filtrar por situação').vm.$emit('update:modelValue', 'reversed')
    await flushPromises()

    // Sales 21 · case 4: the URL says "cancelado"
    expect(router.currentRoute.value.query).toEqual({ situacao: 'cancelado', periodo: 'mes' })
    expect(list.mock.calls.at(-1)![0]).toMatchObject({ status: 'reversed', page: 1 })
    expect(wrapper!.text()).toContain('Nenhum lançamento encontrado com esses filtros.')

    await wrapper!.findAll('button').find((button) => button.text() === 'Limpar filtros')!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({})
    expect(list.mock.calls.at(-1)![0]).toEqual({ search: '', status: null, source: null, confirmedFrom: null, page: 1 })
  })

  it('renders lines without links when the child routes are missing', async () => {
    // Sales 10 · case 12
    vi.spyOn(salesService, 'listPostings').mockResolvedValue(postingsPage(POSTINGS))
    await mountView()

    expect(wrapper!.find('[data-part="posting-link"]').exists()).toBe(false)
    expect(wrapper!.findAll('button').some((button) => button.text() === 'Novo Lançamento')).toBe(false)
    expect(wrapper!.get('[data-part="summary"]').text()).toContain('R$ 18.432,50')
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

  it('opens the days without sales from the header and from a link, and clears the URL', async () => {
    // Sales 29 · case 17
    vi.spyOn(salesService, 'listPostings').mockResolvedValue(postingsPage(POSTINGS))
    const list = vi.spyOn(salesService, 'listClosedDays').mockResolvedValue([])
    await mountView('/vendas')
    expect(list).not.toHaveBeenCalled()
    await wrapper!.findAll('button').find((node) => node.text() === 'Dias sem vendas')!.trigger('click')
    await flushPromises()
    expect(document.body.textContent).toContain('Marque os dias em que o restaurante não vendeu.')
    wrapper!.unmount()
    document.body.innerHTML = ''

    await mountView('/vendas?abrir=dias-sem-vendas')

    expect(document.body.textContent).toContain('Marque os dias em que o restaurante não vendeu.')
    expect(router.currentRoute.value.query).toEqual({})
  })
})
