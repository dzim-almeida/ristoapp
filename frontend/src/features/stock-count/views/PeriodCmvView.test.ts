import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import type { Role } from '@/features/auth/types'
import { BaseSegmentedControl, BaseTooltipProvider } from '@/shared/components'

import { CMV_ROUTE_NAME, CYCLE_ROUTE_NAME, OVERVIEW_ROUTE_NAME, RESULT_ROUTE_NAME } from '../constants'
import { CMV_CYCLES, CMV_EMPTY, CT0041_END } from '../fixtures'
import { requireAdmin } from '../route'
import { stockCountService } from '../service'
import { signIn } from '../test-utils'
import PeriodCmvView from './PeriodCmvView.vue'
import StockCountView from './StockCountView.vue'

let wrapper: VueWrapper | undefined
let router: Router

beforeEach(() => {
  setActivePinia(createPinia())
  // Friday 04/12/2026, 12:00 in São Paulo
  vi.useFakeTimers({ toFake: ['Date'] })
  vi.setSystemTime(new Date('2026-12-04T15:00:00Z'))
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.restoreAllMocks()
})

async function mountView(result: typeof CMV_CYCLES | Error, role: Role = 'admin', path = '/contagem/cmv') {
  signIn(role)
  const getCmv = result instanceof Error ? vi.spyOn(stockCountService, 'getCmvCycles').mockRejectedValue(result) : vi.spyOn(stockCountService, 'getCmvCycles').mockResolvedValue(result)
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/contagem', name: OVERVIEW_ROUTE_NAME, component: { render: () => null } },
      { path: '/contagem/cmv', name: CMV_ROUTE_NAME, component: PeriodCmvView, beforeEnter: requireAdmin },
      { path: '/contagem/cmv/ciclos/:executionId', name: CYCLE_ROUTE_NAME, component: { render: () => null } },
      { path: '/contagem/execucoes/:executionId/resultado', name: RESULT_ROUTE_NAME, component: { render: () => null } },
    ],
  })
  await router.push(path)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(RouterView)) },
    { attachTo: document.body, global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] } },
  )
  await flushPromises()
  return getCmv
}

describe('PeriodCmvView', () => {
  it('opens on the current week, and a new mode changes the URL and the call', async () => {
    // Stock-Count 24 · case 10
    const getCmv = await mountView(CMV_CYCLES)
    // F17 (2026-12-04): the current week is asked only up to today, which the API accepts
    expect(getCmv).toHaveBeenCalledWith('2026-11-30', '2026-12-04')
    expect(wrapper!.get('[data-part="period-label"]').text()).toContain('30/11 a 06/12/2026')
    expect(wrapper!.get('h1').text()).toBe('CMV por período')
    // G03a: no day mode, a cycle never lasts a day
    expect(wrapper!.getComponent(BaseSegmentedControl).props('options').map((option: { label: string }) => option.label)).toEqual(['Semana', 'Quinzena', 'Mês', 'Datas livres'])

    wrapper!.getComponent(BaseSegmentedControl).vm.$emit('update:modelValue', 'mes')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ modo: 'mes', de: '2026-12-01' })
    expect(getCmv).toHaveBeenLastCalledWith('2026-12-01', '2026-12-04')
  })

  it('shows the sum of the closed cycles, how many, how many were revised, the banner and one row per cycle', async () => {
    // Stock-Count 32 · case 09 (G03a, proposal A)
    await mountView(CMV_CYCLES)
    expect(wrapper!.get('[data-part="cmv-total"]').text()).toBe('R$ 2.886,65')
    expect(wrapper!.get('[data-part="cmv-seal"]').text()).toBe('CMV fechado')
    expect(wrapper!.get('[data-part="cmv-cycles"]').text()).toBe('3')
    expect(wrapper!.get('[data-part="cmv-revised"]').text()).toBe('1 ciclo')
    expect(wrapper!.get('[data-part="cmv-revision-banner"]').text()).toContain('O ciclo de 22/11 a 29/11 foi revisado em 06/12.')
    expect(wrapper!.get('[data-part="cmv-revision-banner"]').text()).toContain('Foi corrigido por estorno de Filé mignon')
    const rows = wrapper!.findAll('tbody tr')
    expect(rows.map((row) => row.get('[data-part="cycle-span"]').text())).toEqual(['01/11 22:35 a 08/11 22:41', '08/11 22:41 a 22/11 22:40', '22/11 22:40 a 29/11 22:48'])
    expect(rows.map((row) => row.get('[data-part="cycle-code"]').text())).toEqual(['CT-0030', 'CT-0036', 'CT-0041'])
    expect(rows.map((row) => row.get('[data-part="cycle-total"]').text())).toEqual(['R$ 689,40', 'R$ 1.436,05', 'R$ 761,20'])
    expect(rows.map((row) => row.get('[data-part="cycle-situation"]').text())).toEqual(['Fechado', 'Fechado', 'Revisado em 06/12'])
    // No seal, no day by day, no sales (146 to 148)
    expect(wrapper!.text()).not.toMatch(/Exato|Rateado|Estimado|Dia a dia|faturamento/)
    // The note of the average cost only in the cycle with a partial count (D3)
    expect(wrapper!.findAll('[data-part="cycle-partial-note"]')).toHaveLength(1)
    expect(rows[1]!.get('[data-part="cycle-partial-note"]').text()).toContain('Este ciclo teve contagem parcial.')
    expect(rows[0]!.find('[data-part="cycle-partial-note"]').exists()).toBe(false)
    // The closing opens the cycle by item
    await rows[2]!.get('a').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(CYCLE_ROUTE_NAME)
    expect(router.currentRoute.value.params.executionId).toBe(CT0041_END.execution.id)
  })

  it('reads the period of the URL', async () => {
    // Stock-Count 24 · case 10 (D4)
    const getCmv = await mountView(CMV_CYCLES, 'admin', '/contagem/cmv?modo=livre&de=2026-11-23&ate=2026-11-29')
    expect(getCmv).toHaveBeenCalledWith('2026-11-23', '2026-11-29')
  })

  it('warns of an incomplete cycle without any value, with the link to its closing', async () => {
    // Stock-Count 32 · case 10 (G06n, "Ciclo incompleto (insumo sem medição)")
    await mountView({ ...CMV_CYCLES, incomplete: CMV_EMPTY.incomplete })
    const notice = wrapper!.get('[data-part="cmv-incomplete"]')
    expect(notice.text()).toContain('O ciclo de 29/11 a 06/12 fica fora do relatório: 3 insumos sem medição no fechamento. Uma contagem tardia completa o ciclo.')
    expect(notice.text()).not.toMatch(/R\$/)
    await notice.get('a').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(RESULT_ROUTE_NAME)
    expect(router.currentRoute.value.params.executionId).toBe(CMV_EMPTY.incomplete[0]!.end.execution.id)
  })

  it('gives one notice per incomplete cycle, with its own count of items', async () => {
    // Stock-Count 32 · case 10
    const first = CMV_EMPTY.incomplete[0]!
    const second = { ...first, end: { ...first.end, execution: { ...first.end.execution, id: 'b7c8d9e0-1f2a-4b3c-9d4e-5f6a7b8c9d0e' } }, missing_items: 1 }
    await mountView({ ...CMV_EMPTY, incomplete: [CMV_EMPTY.incomplete[0]!, second] })
    const notices = wrapper!.findAll('[data-part="cmv-incomplete"]')
    expect(notices).toHaveLength(2)
    expect(notices[0]!.text()).toContain('O ciclo de 29/11 a 06/12 fica fora do relatório: 3 insumos sem medição no fechamento.')
    expect(notices[1]!.text()).toContain('O ciclo de 29/11 a 06/12 fica fora do relatório: 1 insumo sem medição no fechamento.')
  })

  it('tells there is no closed cycle in the period, with its dates, and keeps the incomplete one visible', async () => {
    // Stock-Count 32 · case 11 (G06n, "Nenhum ciclo fechado no período")
    await mountView(CMV_EMPTY)
    const empty = wrapper!.get('[data-part="cmv-empty"]').text()
    expect(empty).toContain('Nenhum ciclo fechado entre 30/11/2026 e 06/12/2026.')
    expect(empty).not.toContain('O CMV aparece quando dois fechamentos seguidos estão completos.')
    expect(wrapper!.find('[data-part="cmv-cards"]').exists()).toBe(false)
    expect(wrapper!.find('[data-part="cmv-incomplete"]').exists()).toBe(true)
  })

  it('shows the network failure with "Tentar novamente"', async () => {
    // Stock-Count 24 · case 11
    const getCmv = await mountView(new Error('network'))
    expect(wrapper!.get('[data-part="cmv-error"]').text()).toContain('Não foi possível calcular o CMV')
    getCmv.mockResolvedValue({ ...CMV_EMPTY, incomplete: [] })
    await wrapper!.get('[data-part="cmv-error"] button').trigger('click')
    await flushPromises()
    expect(wrapper!.get('[data-part="cmv-empty"]').text()).toContain('Nenhum ciclo fechado entre 30/11/2026 e 06/12/2026.')
  })

  it('sends the stockist back to the overview, where only the admin has "CMV por período"', async () => {
    // Stock-Count 24 · case 12
    await mountView(CMV_CYCLES, 'stockist')
    expect(router.currentRoute.value.name).toBe(OVERVIEW_ROUTE_NAME)
  })
})

describe('StockCountView after Stock-Count 24', () => {
  async function overview(role: Role) {
    signIn(role)
    router = createRouter({
      history: createMemoryHistory(),
      routes: [
        { path: '/contagem', name: OVERVIEW_ROUTE_NAME, component: StockCountView },
        { path: '/contagem/cmv', name: CMV_ROUTE_NAME, component: { render: () => null } },
      ],
    })
    await router.push('/contagem')
    wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(RouterView)) }, { attachTo: document.body, global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false, enabled: false } } }) }]] } })
    await flushPromises()
  }

  it('shows "CMV por período" only to the admin', async () => {
    // Stock-Count 24 · case 12 (D1)
    await overview('admin')
    await wrapper!.get('[data-part="period-cmv"]').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(CMV_ROUTE_NAME)
    wrapper!.unmount()
    await overview('stockist')
    expect(wrapper!.find('[data-part="period-cmv"]').exists()).toBe(false)
  })
})
