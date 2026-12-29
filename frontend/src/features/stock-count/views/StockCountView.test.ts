import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import type { Router } from 'vue-router'

import type { Role } from '@/features/auth/types'
import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { EXECUTIONS, NOW, OVERVIEW, RESPONSIBLES, page } from '../test-support/fixtures'
import { CMV_ROUTE_NAME } from '../constants'
import { stockCountService } from '../service'
import { mockScreenWidth } from '../test-support/test-screen'
import { signIn, testRouter } from '../test-support/test-utils'
import StockCountView from './StockCountView.vue'

let wrapper: VueWrapper | undefined
let router: Router

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

beforeEach(() => {
  setActivePinia(createPinia())
  vi.useFakeTimers({ toFake: ['Date'] })
  vi.setSystemTime(NOW)
  vi.spyOn(stockCountService, 'getOverview').mockResolvedValue(OVERVIEW)
  vi.spyOn(stockCountService, 'listExecutions').mockImplementation(async () => page(EXECUTIONS, { total_items: 24, total_pages: 2 }))
  vi.spyOn(stockCountService, 'listItemGroupOptions').mockResolvedValue([])
  vi.spyOn(stockCountService, 'listResponsibles').mockResolvedValue(RESPONSIBLES)
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.restoreAllMocks()
})

async function mountView(role: Role = 'admin', path = '/contagem', withLater = true) {
  signIn(role)
  router = testRouter(withLater)
  if (withLater) router.addRoute({ path: '/contagem/cmv', name: CMV_ROUTE_NAME, component: { render: () => null } })
  await router.push(path)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(StockCountView)) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  await flushPromises()
  return wrapper
}

const headerButtons = () => wrapper!.findAll('[data-part="header-actions"] button').map((button) => button.text())

describe('StockCountView', () => {
  it('says the cycle is still open, with the days since the last complete count (Stock-Count 32 · case 07b)', async () => {
    // Stock-Count 32 §16 · case 07b: the last complete count 8 days ago
    vi.mocked(stockCountService.getOverview).mockResolvedValue({ ...OVERVIEW, today: '2026-12-07', last_complete_count_at: '2026-11-29T22:48:00Z' })
    await mountView('admin')
    expect(wrapper!.get('[data-part="cycle-notice"]').text()).toContain('O ciclo da semana ainda não fechou: a última contagem completa foi há 8 dias.')
    expect(wrapper!.get('[data-part="cycle-notice"]').text()).not.toContain('CMV estimado')
  })

  it('shows the admin "CMV por período" and "Nova contagem", the three indicators and only the list of counts', async () => {
    // Stock-Count 54 · cases 01 and 04
    await mountView('admin')

    expect(wrapper!.find('[data-part="module"]').exists()).toBe(false)
    expect(wrapper!.get('h1').text()).toBe('Visão Geral de Contagem')
    expect(wrapper!.text()).toContain('Acompanhe as contagens e valide os resultados.')
    expect(headerButtons()).toEqual(['CMV por período', 'Nova contagem'])
    expect(wrapper!.text()).not.toContain('Nova rotina')
    expect(wrapper!.text()).not.toContain('Gerenciar grupos')
    expect(wrapper!.find('[data-part="tabs"]').exists()).toBe(false)
    expect(wrapper!.findAll('[role="radio"]')).toHaveLength(0)
    expect(wrapper!.get('[data-part="indicators"]').text()).toContain('18')
    expect(wrapper!.findAll('[data-part="indicators"] li')).toHaveLength(3)
    expect(wrapper!.findAll('tbody tr')).toHaveLength(6)
    expect(wrapper!.get('[data-part="range"]').text()).toBe('Exibindo 1 a 6 de 24 contagens')
    expect(wrapper!.find('[data-part="responsible-filter"]').exists()).toBe(true)
    expect(stockCountService.listResponsibles).toHaveBeenCalled()
    // The overview does not read the item groups: only the new count screen does
    expect(stockCountService.listItemGroupOptions).not.toHaveBeenCalled()
    expect('listRoutines' in stockCountService).toBe(false)

    // Stock-Count 55: "Nova contagem" opens /contagem/nova
    await wrapper!.findAll('[data-part="header-actions"] button').find((button) => button.text() === 'Nova contagem')!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.fullPath).toBe('/contagem/nova')
  })

  it('shows the stockist only "Nova contagem", without the responsible filter nor the row menu', async () => {
    // Stock-Count 54 · case 02
    await mountView('stockist')

    expect(headerButtons()).toEqual(['Nova contagem'])
    expect(wrapper!.find('[data-part="responsible-filter"]').exists()).toBe(false)
    expect(wrapper!.findAll('tbody tr')[0]!.find('button').exists()).toBe(false)
    expect(stockCountService.listResponsibles).not.toHaveBeenCalled()
  })

  it('says no "execução" and lists the counts by their title', async () => {
    await mountView('admin', '/contagem')

    expect(stockCountService.listExecutions).toHaveBeenCalled()
    expect(wrapper!.text()).not.toMatch(/execuç/i)
    expect(wrapper!.findAll('tbody tr').map((row) => row.get('[data-part="title"]').text())[0]).toBe('Câmara fria — sexta')
  })

  it('renders without the later routes: no buttons and no links, no error', async () => {
    // Stock-Count 07 · case 19
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => {})
    await mountView('admin', '/contagem', false)

    expect(headerButtons()).toEqual([])
    expect(wrapper!.findAll('tbody a')).toHaveLength(0)
    expect(wrapper!.findAll('tbody tr')).toHaveLength(6)
    expect(warn).not.toHaveBeenCalled()
  })

  it('writes a new situation in the URL, asks the API on page 1 and clears the filters', async () => {
    // Stock-Count 07 · case 20
    await mountView('admin', '/contagem?pagina=2')
    const listExecutions = vi.mocked(stockCountService.listExecutions)
    expect(listExecutions).toHaveBeenLastCalledWith(expect.objectContaining({ page: 2 }))

    const selects = wrapper!.findAllComponents(BaseSelect)
    const status = selects.find((select) => select.props('label') === 'Filtrar por situação')!
    status.vm.$emit('update:modelValue', 'completed')
    await flushPromises()

    expect(router.currentRoute.value.query).toEqual({ situacao: 'concluida' })
    expect(listExecutions).toHaveBeenLastCalledWith(expect.objectContaining({ status: 'completed', page: 1 }))

    listExecutions.mockResolvedValue(page([]))
    await flushPromises()
    const period = wrapper!.findAllComponents(BaseSelect).find((select) => select.props('label') === 'Filtrar por período')!
    period.vm.$emit('update:modelValue', 'month')
    await flushPromises()
    expect(listExecutions).toHaveBeenLastCalledWith(
      expect.objectContaining({ status: 'completed', dateFrom: '2026-11-01', dateTo: '2026-11-24' }),
    )

    await wrapper!.findAll('button').find((button) => button.text() === 'Limpar filtros')!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({})
  })

  it('keeps the table when the indicators fail, and shows the error of the list', async () => {
    vi.mocked(stockCountService.getOverview).mockRejectedValue(new Error('network'))
    vi.mocked(stockCountService.listExecutions).mockRejectedValue(new Error('network'))
    await mountView('admin')

    expect(wrapper!.get('[data-part="indicators"]').text()).toContain('—')
    expect(wrapper!.text()).toContain('Não foi possível carregar as contagens')

    vi.mocked(stockCountService.listExecutions).mockResolvedValue(page(EXECUTIONS))
    await wrapper!.findAll('button').find((button) => button.text() === 'Tentar novamente')!.trigger('click')
    await flushPromises()
    expect(wrapper!.findAll('tbody tr')).toHaveLength(6)
  })

  it('opens the reversal from the row menu with the display name of the count', async () => {
    // Stock-Count 54 · case 05
    await mountView('admin')
    await wrapper!.findAll('tbody tr')[3]!.get('[data-part="row-menu"]').trigger('keydown', { key: 'Enter' })
    await flushPromises()
    ;[...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((item) => item.textContent?.trim() === 'Estornar contagem')!.click()
    await flushPromises()

    const dialog = document.querySelector('[role="dialog"]')!
    expect(dialog.textContent).toContain(EXECUTIONS[3]!.display_name)
  })
})

describe('StockCountView on a phone (Stock-Count 13)', () => {
  afterEach(() => vi.unstubAllGlobals())

  // Assign and cancel of an open count live in the three dots of its row (c05037c)
  const chooseInRowMenu = async (row: number, text: string) => {
    await wrapper!.findAll('tbody tr')[row]!.get('[data-part="row-menu"]').trigger('keydown', { key: 'Enter' })
    await flushPromises()
    ;[...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((item) => item.textContent?.trim() === text)!.click()
    await flushPromises()
  }

  it('cancels an open count straight from its row, staying on the overview with its filters (pending item 15)', async () => {
    const cancel = vi.spyOn(stockCountService, 'cancelExecution').mockResolvedValue({} as never)
    await mountView('admin', '/contagem')
    const path = router.currentRoute.value.fullPath

    await chooseInRowMenu(0, 'Cancelar contagem')
    const reason = document.querySelector<HTMLTextAreaElement>('textarea[name="reason"]')!
    reason.value = 'Contagem aberta por engano.'
    reason.dispatchEvent(new Event('input'))
    await flushPromises()
    ;[...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === 'Cancelar contagem')!.click()
    await flushPromises()

    expect(cancel).toHaveBeenCalledWith(EXECUTIONS[0]!.id, 'Contagem aberta por engano.')
    expect(wrapper!.text()).toContain('Contagem cancelada.')
    expect(router.currentRoute.value.fullPath).toBe(path)
  })

  it('assigns an open count from its row', async () => {
    vi.spyOn(stockCountService, 'assignExecution').mockResolvedValue({} as never)
    await mountView('admin', '/contagem')

    await chooseInRowMenu(0, 'Atribuir contagem')
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain(EXECUTIONS[0]!.code)
  })

  it('turns the header buttons into a "+" with the menu of the role', async () => {
    // Stock-Count 54 · case 03
    mockScreenWidth(390)
    await mountView('admin')

    expect(wrapper!.find('[data-part="header-actions"]').exists()).toBe(false)
    const trigger = wrapper!.get('[data-part="header-menu"]')
    expect(trigger.attributes('aria-label')).toBe('Ações da contagem')
    await trigger.trigger('keydown', { key: 'Enter' })
    await flushPromises()
    const items = [...document.querySelectorAll('[role="menuitem"]')].map((item) => item.textContent?.trim())
    expect(items).toEqual(['CMV por período', 'Nova contagem'])
  })

  it('gives the stockist only "Nova contagem" in the menu', async () => {
    // Stock-Count 13 · case 13
    mockScreenWidth(390)
    await mountView('stockist')

    const trigger = wrapper!.get('[data-part="header-menu"]')
    await trigger.trigger('keydown', { key: 'Enter' })
    await flushPromises()
    expect([...document.querySelectorAll('[role="menuitem"]')].map((item) => item.textContent?.trim())).toEqual(['Nova contagem'])
  })

  it('keeps the filters behind the "Filtros" button', async () => {
    // Stock-Count 13 · case 14
    mockScreenWidth(390)
    await mountView('admin')

    expect(wrapper!.find('[data-part="filters-button"]').exists()).toBe(true)
    expect(wrapper!.findAllComponents(BaseSelect)).toHaveLength(0)
    expect(wrapper!.find('[data-part="card"]').exists()).toBe(true)
  })
})
