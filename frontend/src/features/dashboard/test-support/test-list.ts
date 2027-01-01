// Test only (it imports vitest): opens a "Ver todos" page over the answers of the service.
import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { vi } from 'vitest'
import { type Component, h } from 'vue'
import type { RouteLocationRaw } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import { ROUTES } from '../constants'
import { dashboardService } from '../service'
import { ALL_DISHES, ALL_ITEMS, ALL_PRICES, ALL_SUPPLIERS, NOVEMBER_CMV, NOVEMBER_PERIODS, NOVEMBER_PURCHASES } from './fixtures'
import { testRouter } from './test-utils'

export function mockService() {
  return {
    getPeriods: vi.spyOn(dashboardService, 'getPeriods').mockResolvedValue(NOVEMBER_PERIODS),
    getCmv: vi.spyOn(dashboardService, 'getCmv').mockResolvedValue(NOVEMBER_CMV),
    getPurchases: vi.spyOn(dashboardService, 'getPurchases').mockResolvedValue(NOVEMBER_PURCHASES),
    getItems: vi.spyOn(dashboardService, 'getItems').mockResolvedValue(ALL_ITEMS),
    getDishes: vi.spyOn(dashboardService, 'getDishes').mockResolvedValue(ALL_DISHES),
    getPrices: vi.spyOn(dashboardService, 'getPrices').mockResolvedValue(ALL_PRICES),
    getSuppliers: vi.spyOn(dashboardService, 'getSuppliers').mockResolvedValue(ALL_SUPPLIERS),
  }
}

export async function openList(view: Component, path: RouteLocationRaw) {
  const router = testRouter(Object.values(ROUTES))
  await router.push(path)
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const wrapper = mount(() => h(BaseTooltipProvider, () => h(view)), { global: { plugins: [router, [VueQueryPlugin, { queryClient: client }]] } })
  await flushPromises()
  const texts = (selector: string) => wrapper.findAll(selector).map((each) => each.text().replaceAll('\u00a0', ' '))
  return {
    wrapper,
    router,
    texts,
    /** The cells of each row, as they are read. */
    rows: () => wrapper.findAll('tbody tr[data-key]').map((row) => row.findAll('td').map((cell) => cell.text().replaceAll('\u00a0', ' '))),
    button: (text: string) => wrapper.findAll('button').find((each) => each.text() === text),
  }
}
