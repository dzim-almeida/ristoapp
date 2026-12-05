import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import type { Role } from '@/features/auth/types'
import { BaseSegmentedControl, BaseTooltipProvider } from '@/shared/components'

import { CMV_ROUTE_NAME, OVERVIEW_ROUTE_NAME } from '../constants'
import { CMV_EXACT, CMV_NONE } from '../fixtures'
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

async function mountView(result: typeof CMV_EXACT | Error, role: Role = 'admin', path = '/contagem/cmv') {
  signIn(role)
  const getCmv = result instanceof Error ? vi.spyOn(stockCountService, 'getPeriodCmv').mockRejectedValue(result) : vi.spyOn(stockCountService, 'getPeriodCmv').mockResolvedValue(result)
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/contagem', name: OVERVIEW_ROUTE_NAME, component: { render: () => null } },
      { path: '/contagem/cmv', name: CMV_ROUTE_NAME, component: PeriodCmvView, beforeEnter: requireAdmin },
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
    const getCmv = await mountView(CMV_EXACT)
    // F17 (2026-12-04): the current week is asked only up to today, which the API accepts
    expect(getCmv).toHaveBeenCalledWith('2026-11-30', '2026-12-04')
    expect(wrapper!.get('[data-part="period-label"]').text()).toContain('30/11 a 06/12/2026')
    expect(wrapper!.get('h1').text()).toBe('CMV por período')
    expect(wrapper!.get('[data-part="cmv-total"]').text()).toBe('R$ 763,70')
    expect(wrapper!.get('[data-part="cmv-chart-text"]').text()).toContain('O total da semana é exato.')
    expect(wrapper!.findAll('[data-part="cmv-day"]')).toHaveLength(7)

    wrapper!.getComponent(BaseSegmentedControl).vm.$emit('update:modelValue', 'mes')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ modo: 'mes', de: '2026-12-01' })
    expect(getCmv).toHaveBeenLastCalledWith('2026-12-01', '2026-12-04')
  })

  it('reads the period of the URL', async () => {
    // Stock-Count 24 · case 10 (D4)
    const getCmv = await mountView(CMV_EXACT, 'admin', '/contagem/cmv?modo=livre&de=2026-11-23&ate=2026-11-29')
    expect(getCmv).toHaveBeenCalledWith('2026-11-23', '2026-11-29')
  })

  it('shows the network failure with "Tentar novamente" and "Ainda não há CMV"', async () => {
    // Stock-Count 24 · case 11
    const getCmv = await mountView(new Error('network'))
    expect(wrapper!.get('[data-part="cmv-error"]').text()).toContain('Não foi possível calcular o CMV')
    getCmv.mockResolvedValue(CMV_NONE)
    await wrapper!.get('[data-part="cmv-error"] button').trigger('click')
    await flushPromises()
    expect(wrapper!.get('[data-part="cmv-empty"]').text()).toContain('Ainda não há CMV')
    expect(wrapper!.get('[data-part="cmv-empty"]').text()).toContain('O CMV começa na primeira contagem completa.')
    // F8 (2026-12-04): two complete counts on the same day are one cut (D2)
    expect(wrapper!.get('[data-part="cmv-empty"]').text()).toContain('Outra, num dia seguinte, fecha a primeira semana.')
  })

  it('sends the stockist back to the overview, where only the admin has "CMV por período"', async () => {
    // Stock-Count 24 · case 12
    await mountView(CMV_EXACT, 'stockist')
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
