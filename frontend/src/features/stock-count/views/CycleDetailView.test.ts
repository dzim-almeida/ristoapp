import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import type { Role } from '@/features/auth/types'
import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { CMV_ROUTE_NAME, CYCLE_ROUTE_NAME, OVERVIEW_ROUTE_NAME } from '../constants'
import { CYCLE_DETAIL, SOLD_CYCLE } from '../test-support/fixtures'
import { requireAdmin } from '../route'
import { stockCountService } from '../service'
import { signIn } from '../test-support/test-utils'
import CycleDetailView from './CycleDetailView.vue'

const ID = CYCLE_DETAIL.end.execution.id
let wrapper: VueWrapper | undefined
let router: Router

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

async function mountView(result: typeof CYCLE_DETAIL | Error, role: Role = 'admin') {
  signIn(role)
  const getCycle = result instanceof Error ? vi.spyOn(stockCountService, 'getCycle').mockRejectedValue(result) : vi.spyOn(stockCountService, 'getCycle').mockResolvedValue(result)
  const empty = { render: () => null }
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/contagem', name: OVERVIEW_ROUTE_NAME, component: empty },
      { path: '/contagem/cmv', name: CMV_ROUTE_NAME, component: empty },
      { path: '/contagem/cmv/ciclos/:executionId', name: CYCLE_ROUTE_NAME, component: CycleDetailView, beforeEnter: requireAdmin },
    ],
  })
  await router.push(`/contagem/cmv/ciclos/${ID}`)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(RouterView)) },
    { attachTo: document.body, global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] } },
  )
  await flushPromises()
  return getCycle
}

describe('CycleDetailView', () => {
  it('lists the items with the opening balance, the entries, the closing balance and the CMV, with the totals of the cycle in the footer', async () => {
    // Stock-Count 32 · case 12
    const getCycle = await mountView(CYCLE_DETAIL)
    expect(getCycle).toHaveBeenCalledWith(ID)
    expect(wrapper!.get('h1').text()).toBe('Ciclo de 22/11 22:40 a 29/11 22:48')
    expect(wrapper!.get('[data-part="cycle-code"]').text()).toBe('CT-0041')
    const rows = wrapper!.findAll('tbody tr')
    expect(rows.slice(0, 4).map((row) => row.get('[data-part="item-name"]').text())).toEqual(['Filé mignon', 'Molho de Tomate Rústico', 'Tomate italiano', 'Manjericão'])
    expect(rows[0]!.get('[data-part="item-opening"]').text()).toBe('R$ 400,00')
    expect(rows[0]!.get('[data-part="item-entries"]').text()).toBe('R$ 80,00')
    expect(rows[0]!.get('[data-part="item-closing"]').text()).toBe('R$ 115,00')
    expect(rows[0]!.get('[data-part="item-cmv"]').text()).toBe('R$ 365,00')
    expect(rows[1]!.text()).toContain('Produzido')
    const totals = wrapper!
    expect(totals.get('[data-part="total-opening"]').text()).toBe('R$ 927,70')
    expect(totals.get('[data-part="total-entries"]').text()).toBe('R$ 80,00')
    expect(totals.get('[data-part="total-closing"]').text()).toBe('R$ 232,00')
    expect(totals.get('[data-part="total-cmv"]').text()).toBe('R$ 775,70')
  })

  it('warns "Sobra" in the item whose CMV is below zero, without blocking anything', async () => {
    // Stock-Count 32 · case 12 (T8)
    await mountView(CYCLE_DETAIL)
    const rows = wrapper!.findAll('tbody tr')
    expect(rows[3]!.get('[data-part="item-surplus"]').text()).toBe('Sobra')
    expect(rows[3]!.get('[data-part="item-cmv"]').text()).toBe('R$ -5,00')
    expect(wrapper!.findAll('[data-part="item-surplus"]')).toHaveLength(1)
  })

  it('tells a cycle that is not closed with the text of the API, and a network failure with "Tentar novamente"', async () => {
    // Stock-Count 32 · case 12
    await mountView(new ApiError(409, 'CYCLE_NOT_CLOSED', 'Este ciclo está incompleto: faltam insumos sem medição.'))
    expect(wrapper!.get('[data-part="cycle-unavailable"]').text()).toContain('Este ciclo está incompleto: faltam insumos sem medição.')
    wrapper!.unmount()
    await mountView(new ApiError(404, 'CYCLE_NOT_FOUND', 'Ciclo não encontrado.'))
    expect(wrapper!.get('[data-part="cycle-unavailable"]').text()).toContain('Ciclo não encontrado.')
    wrapper!.unmount()
    const getCycle = await mountView(new Error('network'))
    expect(wrapper!.get('[data-part="cycle-error"]').text()).toContain('Não foi possível carregar o ciclo')
    getCycle.mockResolvedValue(CYCLE_DETAIL)
    await wrapper!.get('[data-part="cycle-error"] button').trigger('click')
    await flushPromises()
    expect(wrapper!.find('[data-part="total-cmv"]').exists()).toBe(true)
  })

  it('goes back to the CMV, and sends the stockist back to the overview', async () => {
    // Stock-Count 32 · case 12
    await mountView(CYCLE_DETAIL)
    await wrapper!.get('[data-part="back-to-cmv"]').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(CMV_ROUTE_NAME)
    wrapper!.unmount()
    await mountView(CYCLE_DETAIL, 'stockist')
    expect(router.currentRoute.value.name).toBe(OVERVIEW_ROUTE_NAME)
  })
})

describe('CycleDetailView with the sales read (Stock-Count 61 · case 18)', () => {
  it('has the panel of the sales before the items, only with them', async () => {
    await mountView(CYCLE_DETAIL)
    expect(wrapper!.find('[data-part="cycle-sales"]').exists()).toBe(false)
    wrapper!.unmount()
    await mountView({ ...CYCLE_DETAIL, ...SOLD_CYCLE })
    expect(wrapper!.get('[data-part="sales-percent"]').text()).toBe('27,7%')
    expect(wrapper!.html().indexOf('data-part="cycle-sales"')).toBeLessThan(wrapper!.html().indexOf('cycle-items-title'))
  })
})
