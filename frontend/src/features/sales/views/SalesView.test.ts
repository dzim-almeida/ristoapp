import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { AxiosError, AxiosHeaders } from 'axios'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseDateRangePicker, BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { NEW_POSTING_ROUTE_NAME, POSTING_ROUTE_NAME } from '../constants'
import { closedDay, MISSING_DAYS, NEVER_POSTED_STATUS, OVERDUE_STATUS, postingDetail, POSTINGS, postingsPage, SUMMARY } from '../fixtures'
import { salesService } from '../service'
import SalesView from './SalesView.vue'

let router: Router
let wrapper: VueWrapper | undefined

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

async function mountView(path = '/vendas', { postingRoute = false, newPostingRoute = false } = {}) {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Carlos André', email: 'carlos@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'admin', is_owner: false },
  })
  // Only /vendas unless a test asks for the upload or the posting route
  const stub = { render: () => null }
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/vendas', name: 'vendas', component: stub },
      ...(newPostingRoute ? [{ path: '/vendas/novo', name: NEW_POSTING_ROUTE_NAME, component: stub }] : []),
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

const buttonNamed = (name: string) =>
  [...document.querySelectorAll('button')].find((node) => (node.getAttribute('aria-label') ?? node.textContent?.trim()) === name)!

const select = (label: string) => wrapper!.findAllComponents(BaseSelect).find((component) => component.props('label') === label)!

beforeEach(() => {
  setActivePinia(createPinia())
  vi.useFakeTimers({ toFake: ['Date'] })
  vi.setSystemTime(new Date('2026-11-18T15:00:00-03:00'))
  vi.spyOn(salesService, 'getPostingsSummary').mockResolvedValue(SUMMARY)
  vi.spyOn(salesService, 'getStatus').mockResolvedValue(OVERDUE_STATUS)
  vi.spyOn(salesService, 'getMissingDays').mockResolvedValue({ since: null, ranges: [], total_days: 0 })
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.restoreAllMocks()
})

describe('SalesView', () => {
  it('renders the header, reminder, cards, table and guidance', async () => {
    // Sales 10 · case 11
    const list = vi.spyOn(salesService, 'listPostings').mockResolvedValue(postingsPage(POSTINGS, { total_items: 24, total_pages: 2 }))
    await mountView()

    expect(wrapper!.get('h1').text()).toBe('Vendas')
    expect(wrapper!.find('[data-part="module"]').exists()).toBe(false)
    // Sales 41 §8.1
    expect(wrapper!.text()).toContain(
      'Lance as vendas do caixa para acompanhar o faturamento e o consumo esperado pelas fichas. O estoque não muda.',
    )
    expect(wrapper!.text()).not.toContain('divergência')
    expect(wrapper!.text()).toContain('Frequência: Semanal')
    expect(wrapper!.get('[data-part="reminder-title"]').text()).toBe('Vendas lançadas até 09/11, há 10 dias')
    expect(wrapper!.get('[data-part="summary-title"]').text()).toBe('Todas as vendas lançadas')
    expect(wrapper!.find('[data-part="missing-days"]').exists()).toBe(false)
    expect(wrapper!.get('[data-part="summary"]').text()).toContain('R$ 18.432,50')
    expect(wrapper!.get('[data-part="range"]').text()).toMatch(/^Exibindo 1 a \d+ de 24 lançamentos$/)
    expect(wrapper!.findAll('tbody tr')).toHaveLength(5)
    expect(wrapper!.get('[data-part="guidance"]').text()).toContain('Cancelar um lançamento pede só a justificativa: o estoque não muda.')
    expect(list).toHaveBeenCalledWith({ search: '', status: null, source: null, salesFrom: null, salesTo: null, page: 1 })
    expect(salesService.getPostingsSummary).toHaveBeenCalledWith({ from: null, to: null })
  })

  it('says the shortfalls are gone when an old link lands here, and clears the query', async () => {
    // Sales 21 · case 16
    vi.spyOn(salesService, 'listPostings').mockResolvedValue(postingsPage(POSTINGS))
    await mountView('/vendas?aviso=divergencias')

    expect(wrapper!.get('[data-part="shortfalls-gone"]').text()).toBe(
      'As divergências não existem mais: as vendas não mudam o estoque.',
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
    const reason = dialog.querySelector<HTMLTextAreaElement>('textarea[name="reason"]')!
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
    // Sales 41 · §7: the period is the one of the sales days
    expect(list.mock.calls[0]![0]).toMatchObject({ salesFrom: '2026-11-01', salesTo: '2026-11-18' })
    expect(salesService.getPostingsSummary).toHaveBeenCalledWith({ from: '2026-11-01', to: '2026-11-18' })
    expect(wrapper!.get('[data-part="summary-title"]').text()).toBe('Vendas de novembro/2026')

    select('Filtrar por situação').vm.$emit('update:modelValue', 'reversed')
    await flushPromises()

    // Sales 21 · case 4: the URL says "cancelado"
    expect(router.currentRoute.value.query).toEqual({ situacao: 'cancelado', periodo: 'mes' })
    expect(list.mock.calls.at(-1)![0]).toMatchObject({ status: 'reversed', page: 1 })
    expect(wrapper!.text()).toContain('Nenhum lançamento com esses filtros.')

    await wrapper!.findAll('button').find((button) => button.text() === 'Limpar filtros')!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({})
    expect(list.mock.calls.at(-1)![0]).toEqual({ search: '', status: null, source: null, salesFrom: null, salesTo: null, page: 1 })
  })

  it('renders lines without links when the child routes are missing', async () => {
    // Sales 10 · case 12
    vi.spyOn(salesService, 'listPostings').mockResolvedValue(postingsPage(POSTINGS))
    await mountView()

    expect(wrapper!.find('[data-part="posting-link"]').exists()).toBe(false)
    expect(wrapper!.findAll('button').some((button) => button.text() === 'Lançar vendas' && button.element.closest('header'))).toBe(false)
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

    await wrapper!.findAll('button').find((button) => button.text() === 'Frequência: Semanal')!.trigger('click')
    await flushPromises()
    const dialog = () => document.querySelector<HTMLElement>('[role="dialog"]')
    ;[...dialog()!.querySelectorAll<HTMLElement>('[role="radio"]')][2]!.click()
    await flushPromises()
    const save = () => [...dialog()!.querySelectorAll('button')].find((node) => node.textContent?.trim() === 'Salvar')!
    save().click()
    await flushPromises()

    expect(update).toHaveBeenLastCalledWith('monthly')
    expect(dialog()!.textContent).toContain('Não foi possível salvar a frequência.')

    vi.mocked(salesService.getStatus).mockResolvedValue({ ...OVERDUE_STATUS, rhythm: 'monthly' })
    save().click()
    await flushPromises()

    expect(dialog()).toBeNull()
    expect(wrapper!.text()).toContain('Frequência atualizada.')
    expect(wrapper!.text()).toContain('Frequência: Mensal')
  })

  it('reads the saved rhythm when the status fails', async () => {
    // Code review of Sales 10: the button showed "Semanal" (the default) without the status
    vi.mocked(salesService.getStatus).mockRejectedValue(new Error('Network Error'))
    const settings = vi.spyOn(salesService, 'getSettings').mockResolvedValue({ rhythm: 'daily' })
    vi.spyOn(salesService, 'listPostings').mockResolvedValue(postingsPage(POSTINGS))
    await mountView()

    expect(settings).toHaveBeenCalledTimes(1)
    expect(wrapper!.text()).toContain('Frequência: Diária')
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

  it('posts or marks a missing range, and the line goes away once marked', async () => {
    // Sales 41 · case 05
    vi.spyOn(salesService, 'listPostings').mockResolvedValue(postingsPage(POSTINGS))
    vi.spyOn(salesService, 'listClosedDays').mockResolvedValue([])
    const missing = vi.mocked(salesService.getMissingDays).mockResolvedValue(MISSING_DAYS)
    const mark = vi.spyOn(salesService, 'markClosedDays').mockResolvedValue([closedDay({ day: '2026-11-10' })])
    await mountView('/vendas', { newPostingRoute: true })

    buttonNamed('Lançar vendas de 27/10 a 29/10').click()
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(NEW_POSTING_ROUTE_NAME)
    expect(router.currentRoute.value.query).toEqual({ de: '2026-10-27', ate: '2026-10-29' })
    await router.push('/vendas')
    await flushPromises()

    buttonNamed('Marcar sem vendas de 10/11').click()
    await flushPromises()
    expect(wrapper!.findComponent(BaseDateRangePicker).props('modelValue')).toEqual({ start: '2026-11-10', end: '2026-11-10' })

    missing.mockResolvedValue({ ...MISSING_DAYS, ranges: [MISSING_DAYS.ranges[1]!], total_days: 3 })
    buttonNamed('Marcar').click()
    await flushPromises()

    expect(mark).toHaveBeenCalledWith('2026-11-10', '2026-11-10')
    expect(wrapper!.findAll('[data-part="range-line"]').map((line) => line.text())).toEqual(['27/10 a 29/10 · 3 dias'])
  })

  it('fills the dialog from a link with the range', async () => {
    // Sales 41 · §5
    vi.spyOn(salesService, 'listPostings').mockResolvedValue(postingsPage(POSTINGS))
    vi.spyOn(salesService, 'listClosedDays').mockResolvedValue([])
    await mountView('/vendas?abrir=dias-sem-vendas&de=2026-11-03&ate=2026-11-05')

    expect(wrapper!.findComponent(BaseDateRangePicker).props('modelValue')).toEqual({ start: '2026-11-03', end: '2026-11-05' })
    expect(router.currentRoute.value.query).toEqual({})
  })

  it('opens the dialog empty when the address asks for a day that does not exist', async () => {
    // Sales 41 · §5
    vi.spyOn(salesService, 'listPostings').mockResolvedValue(postingsPage(POSTINGS))
    vi.spyOn(salesService, 'listClosedDays').mockResolvedValue([])
    await mountView('/vendas?abrir=dias-sem-vendas&de=2026-02-30&ate=2026-02-30')

    expect(wrapper!.findComponent(BaseDateRangePicker).props('modelValue')).toEqual({ start: null, end: null })
    expect(router.currentRoute.value.query).toEqual({})
  })

  it('keeps the whole page when the missing days cannot be read', async () => {
    // Sales 41 · case 06
    vi.spyOn(salesService, 'listPostings').mockResolvedValue(postingsPage(POSTINGS))
    vi.mocked(salesService.getMissingDays).mockRejectedValue(new Error('Network Error'))
    await mountView()

    expect(wrapper!.find('[data-part="missing-days"]').exists()).toBe(false)
    expect(wrapper!.get('[data-part="summary"]').text()).toContain('R$ 18.432,50')
    expect(wrapper!.findAll('tbody tr')).toHaveLength(5)
  })

  it('gives the focus back to the line, or to the title of the block when the line is gone', async () => {
    // Sales 41 · §10
    vi.spyOn(salesService, 'listPostings').mockResolvedValue(postingsPage(POSTINGS))
    vi.spyOn(salesService, 'listClosedDays').mockResolvedValue([])
    vi.spyOn(salesService, 'markClosedDays').mockResolvedValue([closedDay({ day: '2026-11-10' })])
    const missing = vi.mocked(salesService.getMissingDays).mockResolvedValue(MISSING_DAYS)
    await mountView()
    const settle = () => new Promise((resolve) => setTimeout(resolve, 700))
    const open = () => {
      const trigger = buttonNamed('Marcar sem vendas de 10/11')
      trigger.focus()
      trigger.click()
    }

    open()
    await flushPromises()
    buttonNamed('Fechar').click()
    await settle()
    expect(document.activeElement?.getAttribute('aria-label')).toBe('Marcar sem vendas de 10/11')

    open()
    await flushPromises()
    missing.mockResolvedValue({ ...MISSING_DAYS, ranges: [MISSING_DAYS.ranges[1]!], total_days: 3 })
    buttonNamed('Marcar').click()
    await settle()
    // Marked from the line: nothing else to do there, so the dialog closes by itself
    expect(document.querySelector('[role="dialog"]')).toBeNull()
    expect(wrapper!.get('[data-part="notice"]').text()).toBe('10/11 marcado como dia sem vendas.')
    expect(document.activeElement).toBe(wrapper!.get('[data-part="missing-days"] [data-part="title"]').element)
  })

  it('has one warning when the sales are late and days are missing', async () => {
    vi.spyOn(salesService, 'listPostings').mockResolvedValue(postingsPage(POSTINGS))
    vi.mocked(salesService.getMissingDays).mockResolvedValue(MISSING_DAYS)
    await mountView('/vendas', { newPostingRoute: true })

    expect(wrapper!.find('[data-part="reminder"]').exists()).toBe(false)
    expect(wrapper!.get('[data-part="late"]').text()).toContain('Vendas lançadas até 09/11, há 10 dias')
    buttonNamed('Lançar o que falta').click()
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(NEW_POSTING_ROUTE_NAME)
  })

  it('leaves the first posting to the empty list, without a warning', async () => {
    vi.spyOn(salesService, 'listPostings').mockResolvedValue(postingsPage([]))
    vi.mocked(salesService.getStatus).mockResolvedValue(NEVER_POSTED_STATUS)
    await mountView('/vendas', { newPostingRoute: true })

    expect(wrapper!.find('[data-part="reminder"]').exists()).toBe(false)
    expect(wrapper!.text()).toContain('Nenhum lançamento ainda.')
  })
})
