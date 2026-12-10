import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import type { Router } from 'vue-router'

import type { Role } from '@/features/auth/types'
import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { EXECUTIONS, GROUP_OPTIONS, NOW, OVERVIEW, RESPONSIBLES, ROUTINES, page } from '../test-support/fixtures'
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
  vi.spyOn(stockCountService, 'listRoutines').mockImplementation(async (_filters, pageSize) =>
    pageSize === 1 ? page(ROUTINES.slice(0, 1), { total_items: 5 }) : page(ROUTINES),
  )
  vi.spyOn(stockCountService, 'listExecutions').mockImplementation(async (_query, pageSize) =>
    pageSize === 1 ? page(EXECUTIONS.slice(0, 1), { total_items: 24 }) : page(EXECUTIONS, { total_items: 24, total_pages: 2 }),
  )
  vi.spyOn(stockCountService, 'listGroupOptions').mockResolvedValue(GROUP_OPTIONS)
  vi.spyOn(stockCountService, 'listResponsibles').mockResolvedValue(RESPONSIBLES)
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.restoreAllMocks()
})

async function mountView(role: Role = 'admin', path = '/contagem?aba=rotinas', withLater = true) {
  signIn(role)
  router = testRouter(withLater)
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
const tabs = () => wrapper!.findAll('[data-part="tabs"] [role="radio"]').map((tab) => tab.text())

describe('StockCountView', () => {
  it('says the cycle is still open, with the days since the last complete count (Stock-Count 32 · case 07b)', async () => {
    // Stock-Count 32 §16 · case 07b: the last complete count 8 days ago
    vi.mocked(stockCountService.getOverview).mockResolvedValue({ ...OVERVIEW, today: '2026-12-07', last_complete_count_at: '2026-11-29T22:48:00Z' })
    await mountView('admin')
    expect(wrapper!.get('[data-part="cycle-notice"]').text()).toContain('O ciclo da semana ainda não fechou: a última contagem completa foi há 8 dias.')
    expect(wrapper!.get('[data-part="cycle-notice"]').text()).not.toContain('CMV estimado')
  })

  it('shows the admin the three buttons, the indicators and the routines tab', async () => {
    // Stock-Count 07 · case 17
    await mountView('admin')

    expect(wrapper!.get('[data-part="module"]').text()).toBe('Módulo de auditoria e estoque')
    expect(wrapper!.get('h1').text()).toBe('Visão Geral de Contagem')
    expect(wrapper!.text()).toContain('Organize rotinas, acompanhe as contagens e valide os resultados.')
    expect(headerButtons()).toEqual(['Gerenciar grupos', 'Nova contagem', 'Nova rotina'])
    expect(wrapper!.get('[data-part="indicators"]').text()).toContain('18')
    expect(tabs()).toEqual(['Contagens 24', 'Rotinas 5'])
    expect(wrapper!.findAll('tbody tr')).toHaveLength(5)
    expect(wrapper!.get('[data-part="range"]').text()).toBe('Exibindo 1 a 5 de 5 rotinas')
    expect(wrapper!.find('[data-part="responsible-filter"]').exists()).toBe(true)
    expect(stockCountService.listResponsibles).toHaveBeenCalled()
  })

  it('shows the stockist only "Nova contagem", without the responsible filter nor the row menu', async () => {
    // Stock-Count 07 · case 18
    await mountView('stockist')

    expect(headerButtons()).toEqual(['Nova contagem'])
    expect(wrapper!.find('[data-part="responsible-filter"]').exists()).toBe(false)
    expect(wrapper!.findAll('tbody tr')[0]!.find('button').exists()).toBe(false)
    expect(stockCountService.listResponsibles).not.toHaveBeenCalled()
  })

  it('opens on the Contagens tab, the first one, and says no "execução" (Stock-Count 14 · case 10)', async () => {
    await mountView('admin', '/contagem')

    expect(tabs()).toEqual(['Contagens 24', 'Rotinas 5'])
    expect(wrapper!.get('[data-part="tabs"] [role="radio"][aria-checked="true"]').text()).toBe('Contagens 24')
    expect(stockCountService.listExecutions).toHaveBeenCalled()
    expect(wrapper!.text()).not.toMatch(/execuç/i)
  })

  it('renders without the later routes: no buttons and no links, no error', async () => {
    // Stock-Count 07 · case 19
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => {})
    await mountView('admin', '/contagem?aba=rotinas', false)

    expect(headerButtons()).toEqual([])
    expect(wrapper!.findAll('tbody a')).toHaveLength(0)
    expect(wrapper!.findAll('tbody tr')).toHaveLength(5)

    await wrapper!.findAll('[data-part="tabs"] [role="radio"]')[0]!.trigger('click')
    await flushPromises()
    expect(wrapper!.findAll('tbody tr')).toHaveLength(6)
    expect(wrapper!.findAll('tbody a')).toHaveLength(0)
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

  it('filters the routines of an open execution on the page (D5)', async () => {
    await mountView('admin', '/contagem?aba=rotinas&situacao=em-andamento')

    expect(stockCountService.listRoutines).toHaveBeenCalledWith(expect.objectContaining({ situation: 'in_progress', page: 1 }), 100)
    expect(wrapper!.findAll('tbody tr').map((row) => row.get('[data-part="name"]').text())).toEqual(['Bebidas e Bar'])
  })

  it('keeps the table when the indicators fail, and shows the error of the list', async () => {
    vi.mocked(stockCountService.getOverview).mockRejectedValue(new Error('network'))
    vi.mocked(stockCountService.listRoutines).mockRejectedValue(new Error('network'))
    await mountView('admin')

    expect(wrapper!.get('[data-part="indicators"]').text()).toContain('—')
    expect(wrapper!.text()).toContain('Não foi possível carregar as rotinas')

    vi.mocked(stockCountService.listRoutines).mockResolvedValue(page(ROUTINES))
    await wrapper!.findAll('button').find((button) => button.text() === 'Tentar novamente')!.trigger('click')
    await flushPromises()
    expect(wrapper!.findAll('tbody tr')).toHaveLength(5)
  })

  it('pauses a routine and cancels its day from the row menu', async () => {
    // Stock-Count 09 §12
    const pause = vi.spyOn(stockCountService, 'setRoutineStatus').mockResolvedValue({} as never)
    const cancel = vi.spyOn(stockCountService, 'cancelDay').mockResolvedValue({} as never)
    await mountView('admin')
    const menuItems = async () => {
      await wrapper!.findAll('tbody tr')[0]!.get('button[aria-label^="Ações da rotina"]').trigger('keydown', { key: 'Enter' })
      await flushPromises()
      return [...document.querySelectorAll<HTMLElement>('[role="menuitem"]')]
    }

    ;(await menuItems()).find((item) => item.textContent?.trim() === 'Pausar rotina')!.click()
    await flushPromises()
    expect(pause).toHaveBeenCalledWith(ROUTINES[0]!.id, 'paused')
    expect(wrapper!.text()).toContain('Rotina pausada.')

    ;(await menuItems()).find((item) => item.textContent?.trim() === 'Cancelar o dia')!.click()
    await flushPromises()
    const reason = document.querySelector<HTMLTextAreaElement>('textarea[name="reason"]')!
    reason.value = 'Feriado municipal'
    reason.dispatchEvent(new Event('input'))
    await flushPromises()
    ;[...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === 'Cancelar o dia')!.click()
    await flushPromises()
    expect(cancel).toHaveBeenCalledWith(ROUTINES[0]!.id, ROUTINES[0]!.startable_date, 'Feriado municipal')
    expect(wrapper!.text()).toContain('Dia cancelado.')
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
    await mountView('admin', '/contagem?aba=contagens')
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
    await mountView('admin', '/contagem?aba=contagens')

    await chooseInRowMenu(0, 'Atribuir contagem')
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain(EXECUTIONS[0]!.code)
  })

  it('turns the header buttons into a "+" with the menu of the role', async () => {
    // Stock-Count 13 · case 13
    mockScreenWidth(390)
    await mountView('admin')

    expect(wrapper!.find('[data-part="header-actions"]').exists()).toBe(false)
    const trigger = wrapper!.get('[data-part="header-menu"]')
    expect(trigger.attributes('aria-label')).toBe('Ações da contagem')
    await trigger.trigger('keydown', { key: 'Enter' })
    await flushPromises()
    const items = [...document.querySelectorAll('[role="menuitem"]')].map((item) => item.textContent?.trim())
    expect(items).toEqual(['Gerenciar grupos', 'Nova contagem', 'Nova rotina'])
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
