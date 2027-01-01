import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { ROUTES } from '../constants'
import { dashboardService } from '../service'
import { EMPTY_CMV, EMPTY_PERIODS, NOVEMBER_CHART, NOVEMBER_CMV, NOVEMBER_PERIODS, NOVEMBER_PURCHASES, OPEN_CMV, OPEN_PERIODS } from '../test-support/fixtures'
import { testRouter } from '../test-support/test-utils'
import type { Cmv, Periods } from '../types'
import DashboardView from './DashboardView.vue'

const getPeriods = vi.spyOn(dashboardService, 'getPeriods')
const getCmv = vi.spyOn(dashboardService, 'getCmv')
const getDishChart = vi.spyOn(dashboardService, 'getDishChart')
const getPurchases = vi.spyOn(dashboardService, 'getPurchases')

async function open({ periods = NOVEMBER_PERIODS, cmv = NOVEMBER_CMV, path = '/painel' }: { periods?: Periods; cmv?: Cmv; path?: string } = {}) {
  getPeriods.mockResolvedValue(periods)
  getCmv.mockResolvedValue(cmv)
  return mountView(path)
}

async function mountView(path = '/painel') {
  const router = testRouter(Object.values(ROUTES))
  await router.push(path)
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const wrapper = mount(DashboardView, { global: { plugins: [router, [VueQueryPlugin, { queryClient: client }]] } })
  await flushPromises()
  return { wrapper, router }
}

type View = Awaited<ReturnType<typeof mountView>>['wrapper']
/** What the page shows, in order: the parts without a title by their name, the sections by their title. */
const outline = (wrapper: View) =>
  wrapper.findAll('[data-part="alert"], [data-part="summary"], [data-part="empty"], section > header h2').map((part) => part.attributes('data-part') ?? part.text())
const button = (wrapper: View, text: string) => wrapper.findAll('button').find((item) => item.text() === text)

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['Date'], now: new Date('2026-12-10T12:00:00-03:00') })
  getPeriods.mockReset()
  getCmv.mockReset()
  getDishChart.mockReset().mockResolvedValue(NOVEMBER_CHART)
  getPurchases.mockReset().mockResolvedValue(NOVEMBER_PURCHASES)
})
afterEach(() => {
  vi.useRealTimers()
})

const FIRST_COUNT: Periods = { ...OPEN_PERIODS, selected: { ...OPEN_PERIODS.selected, stage: 'first_count' } }
const NO_COUNT: Periods = { ...OPEN_PERIODS, selected: { ...OPEN_PERIODS.selected, stage: 'no_count', start_day: null, first_count: null, last_count: null } }
const NO_COUNT_CMV: Cmv = { ...OPEN_CMV, summary: { ...OPEN_CMV.summary, stock_value: null }, stock: null }

const CLOSED = ['summary', 'Estoque contado', 'Onde foi gasto', 'O que pesou', 'Por que encareceu', 'Como evoluiu']

describe('DashboardView', () => {
  describe('coming back from a list', () => {
    const scrolled: (string | undefined)[] = []
    beforeEach(() => {
      scrolled.length = 0
      HTMLElement.prototype.scrollIntoView = function (this: HTMLElement) {
        scrolled.push(this.dataset.list)
      }
    })

    async function comeBack(block: string, { scrollY = 0 } = {}) {
      vi.stubGlobal('scrollY', scrollY)
      const router = testRouter(Object.values(ROUTES))
      await router.push({ path: '/painel', state: { block } })
      const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
      mount(DashboardView, { attachTo: document.body, global: { plugins: [router, [VueQueryPlugin, { queryClient: client }]] } })
      return router
    }
    const settle = async () => {
      await flushPromises()
      await new Promise((resolve) => requestAnimationFrame(resolve))
    }
    afterEach(() => {
      vi.unstubAllGlobals()
      document.body.innerHTML = ''
    })

    it('shows the block of the list, once everything over it is there', async () => {
      getPeriods.mockResolvedValue(NOVEMBER_PERIODS)
      let answer!: (cmv: Cmv) => void
      getCmv.mockReturnValue(new Promise((resolve) => (answer = resolve)))

      const router = await comeBack('painel-precos')
      await settle()
      expect(scrolled).toEqual([])

      answer(NOVEMBER_CMV)
      await settle()
      expect(scrolled).toEqual(['painel-precos'])
      // Only once: a reload stays where the page is
      expect(router.options.history.state.block).toBeNull()
    })

    it('stays where the person already is', async () => {
      getPeriods.mockResolvedValue(NOVEMBER_PERIODS)
      getCmv.mockResolvedValue(NOVEMBER_CMV)
      await comeBack('painel-precos', { scrollY: 300 })
      await settle()
      expect(scrolled).toEqual([])
    })

    it('stays at the top when the block is not in this period', async () => {
      getPeriods.mockResolvedValue(OPEN_PERIODS)
      getCmv.mockResolvedValue(OPEN_CMV)
      await comeBack('painel-insumos')
      await settle()
      expect(scrolled).toEqual([])
    })
  })

  it.each([
    ['closed', NOVEMBER_PERIODS, NOVEMBER_CMV, CLOSED],
    ['open', OPEN_PERIODS, OPEN_CMV, ['alert', 'summary', 'Estoque contado', 'Perdas', 'Pratos', 'Por que encareceu']],
    ['first_count', FIRST_COUNT, OPEN_CMV, ['alert', 'summary', 'Estoque contado', 'Perdas', 'Pratos', 'Por que encareceu']],
    ['no_count', NO_COUNT, NO_COUNT_CMV, ['summary', 'Estoque contado', 'Perdas', 'Pratos', 'Por que encareceu']],
    ['empty', EMPTY_PERIODS, EMPTY_CMV, ['empty']],
  ])('shows the sections of a period that is %s', async (_stage, periods, cmv, expected) => {
    // case 07
    const { wrapper } = await open({ periods, cmv })

    expect(wrapper.get('h1').text()).toBe('Painel')
    expect(outline(wrapper)).toEqual(expected)
  })

  it('asks both routes at once, with the period of the address', async () => {
    await open({ path: '/painel?periodo=mes&mes=2026-11' })

    expect(getPeriods).toHaveBeenCalledWith({ period: 'month', month: '2026-11' })
    expect(getCmv).toHaveBeenCalledWith({ period: 'month', month: '2026-11' })
  })

  it('shows skeletons until the answers arrive', async () => {
    getPeriods.mockReturnValue(new Promise(() => {}))
    getCmv.mockReturnValue(new Promise(() => {}))
    getDishChart.mockReturnValue(new Promise(() => {}))
    getPurchases.mockReturnValue(new Promise(() => {}))
    const { wrapper } = await mountView()

    expect(outline(wrapper)).toEqual(CLOSED)
    expect(wrapper.get('[data-part="content"]').attributes('aria-busy')).toBe('true')
    expect(wrapper.text()).not.toContain('R$')
  })

  it('shows the error of the page when the periods fail, and asks everything again', async () => {
    // case 08
    getPeriods.mockRejectedValueOnce(new Error('down'))
    getCmv.mockResolvedValue(NOVEMBER_CMV)
    const { wrapper } = await mountView()
    expect(wrapper.text()).toContain('Não foi possível carregar o Painel')
    expect(wrapper.text()).toContain('Verifique sua conexão e tente novamente.')
    expect(outline(wrapper)).toEqual([])

    getPeriods.mockResolvedValue(NOVEMBER_PERIODS)
    await button(wrapper, 'Tentar novamente')!.trigger('click')
    await flushPromises()

    expect(getCmv).toHaveBeenCalledTimes(2)
    expect(outline(wrapper)).toEqual(CLOSED)
  })

  it('shows one error in place of the blocks of /cmv, and asks only it again', async () => {
    getPeriods.mockResolvedValue(NOVEMBER_PERIODS)
    getCmv.mockRejectedValueOnce(new Error('down'))
    const { wrapper } = await mountView()
    expect(wrapper.findAll('[data-part="block-error"]')).toHaveLength(1)
    expect(wrapper.text()).toContain('Não foi possível carregar este bloco')
    expect(wrapper.text()).toContain('Novembro · 2 ciclos')
    expect(outline(wrapper)).toEqual(['O que pesou', 'Por que encareceu'])
    expect(wrapper.text()).toContain('Todos os pratos ativos')

    getCmv.mockResolvedValue(NOVEMBER_CMV)
    await button(wrapper, 'Tentar novamente')!.trigger('click')
    await flushPromises()

    expect(getPeriods).toHaveBeenCalledTimes(1)
    expect(outline(wrapper)).toEqual(CLOSED)
  })

  it('keeps the rest of the page when the purchases fail, and asks only them again', async () => {
    getPurchases.mockRejectedValueOnce(new Error('down'))
    const { wrapper } = await open()
    const section = wrapper.findAll('section').find((each) => each.text().startsWith('Por que encareceu'))!
    expect(section.findAll('[data-part="block-error"]')).toHaveLength(1)
    expect(section.text()).not.toContain('Fornecedores')
    expect(wrapper.text()).toContain('CMV do período por caminho')

    await button(wrapper, 'Tentar novamente')!.trigger('click')
    await flushPromises()

    expect(section.text()).toContain('Fornecedores')
    expect(getPurchases).toHaveBeenCalledTimes(2)
    expect(getCmv).toHaveBeenCalledTimes(1)
  })

  it('offers the last cycle when the period has none', async () => {
    // case 09
    const { wrapper, router } = await open({ periods: EMPTY_PERIODS, cmv: EMPTY_CMV, path: '/painel?periodo=mes&mes=2026-09' })
    expect(wrapper.get('[data-part="empty"] h2').text()).toBe('Nenhum ciclo completo em setembro.')

    await button(wrapper, 'Ver último ciclo')!.trigger('click')
    await flushPromises()

    expect(router.currentRoute.value.query).toEqual({ periodo: 'ultimo-ciclo' })
  })

  it.each([
    [{ first_month: '2025-10', last_month: '2025-10' }, 'Nenhum ciclo completo em outubro de 2025.'],
    [{ period: 'year', first_month: '2025-01', last_month: '2025-12', year: 2025 }, 'Nenhum ciclo completo em 2025.'],
    [{ period: 'custom', first_month: null, last_month: null }, 'Nenhum ciclo completo entre as duas contagens.'],
    [{ period: 'last_3_months' }, 'Nenhum ciclo completo nos últimos 3 meses.'],
  ] as const)('names the period without a cycle (%o)', async (selected, title) => {
    const periods: Periods = { ...EMPTY_PERIODS, last_cycle: null, selected: { ...EMPTY_PERIODS.selected, ...selected } }
    const { wrapper } = await open({ periods, cmv: EMPTY_CMV })

    expect(wrapper.get('[data-part="empty"] h2').text()).toBe(title)
    expect(button(wrapper, 'Ver último ciclo')).toBeUndefined()
  })

  it('keeps the notice of the cycles left out over an empty period', async () => {
    const counts = [{ id: '00000000-0000-4000-8000-000000000003', code: 'CT-0003', day: '2026-09-20', missing_items: 3 }]
    const excluded = [{ cycles: 1, start_day: '2026-09-01', end_day: '2026-09-20', counts }]
    const { wrapper, router } = await open({ periods: { ...EMPTY_PERIODS, selected: { ...EMPTY_PERIODS.selected, excluded } }, cmv: EMPTY_CMV })

    expect(outline(wrapper)).toEqual(['alert', 'empty'])
    await button(wrapper, 'Ver contagem')!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('contagem-resultado')
  })
})
