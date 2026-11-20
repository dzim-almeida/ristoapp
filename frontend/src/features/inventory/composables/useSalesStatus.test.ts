import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { ApiError } from '@/shared/api/errors'

import { inventoryService } from '../service'
import type { SalesStatus } from '../types'
import { useSalesStatus } from './useSalesStatus'

const LATE: SalesStatus = {
  posted_until: '2026-11-09',
  last_confirmed_at: '2026-11-10T09:12:00-03:00',
  rhythm: 'weekly',
  today: '2026-11-18',
  days_behind: 9,
  overdue: true,
}

function login(role: Role) {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role },
  })
}

async function run() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  let result!: ReturnType<typeof useSalesStatus>
  mount(
    defineComponent({
      setup: () => {
        result = useSalesStatus()
        return () => null
      },
    }),
    { global: { plugins: [[VueQueryPlugin, { queryClient }]] } },
  )
  await flushPromises()
  return { result, queryClient }
}

beforeEach(() => {
  setActivePinia(createPinia())
  vi.spyOn(inventoryService, 'getSalesStatus').mockResolvedValue(LATE)
})

afterEach(() => vi.restoreAllMocks())

describe('useSalesStatus', () => {
  it('gives the admin the marker and the reminder', async () => {
    // Inventory 26 · case 03
    login('admin')
    const { result } = await run()
    expect(inventoryService.getSalesStatus).toHaveBeenCalledTimes(1)
    expect(result.state.value).toEqual({ postedUntil: '2026-11-09', daysBehind: 9, overdue: true })
    expect([result.showMarker.value, result.showReminder.value]).toEqual([true, true])
  })

  it('gives the stockist the marker only', async () => {
    // Inventory 26 · case 04
    login('stockist')
    const { result } = await run()
    expect([result.showMarker.value, result.showReminder.value]).toEqual([true, false])
  })

  it('never calls for the cook nor without a user', async () => {
    // Inventory 26 · case 05
    login('cook')
    const cook = await run()
    expect([cook.result.state.value, cook.result.showMarker.value, cook.result.showReminder.value]).toEqual([null, false, false])
    setActivePinia(createPinia())
    const nobody = await run()
    expect(nobody.result.showMarker.value).toBe(false)
    expect(inventoryService.getSalesStatus).not.toHaveBeenCalled()
  })

  it('stays silent on a 403 or a network error, without trying again', async () => {
    // Inventory 26 · case 06
    login('admin')
    vi.mocked(inventoryService.getSalesStatus).mockRejectedValue(new ApiError(403, 'FORBIDDEN_ROLE', 'Sem acesso'))
    const forbidden = await run()
    expect([forbidden.result.state.value, forbidden.result.showMarker.value, forbidden.result.showReminder.value]).toEqual([null, false, false])
    expect(inventoryService.getSalesStatus).toHaveBeenCalledTimes(1)

    vi.mocked(inventoryService.getSalesStatus).mockRejectedValue(new Error('Network Error'))
    const offline = await run()
    expect(offline.result.state.value).toBeNull()
  })

  it('reads again when the sales reload', async () => {
    // Inventory 26 · case 07
    login('admin')
    const { queryClient } = await run()
    await queryClient.invalidateQueries({ queryKey: ['sales'] })
    await flushPromises()
    expect(inventoryService.getSalesStatus).toHaveBeenCalledTimes(2)
  })
})
