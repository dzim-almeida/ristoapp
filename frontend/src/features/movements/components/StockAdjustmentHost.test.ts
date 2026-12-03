import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'
import { isStockAdjustmentAvailable, requestStockAdjustment } from '@/shared/composables/useStockAdjustment'

import { MANUAL_MOVEMENT_GONE } from '../constants'
import StockAdjustmentHost from './StockAdjustmentHost.vue'

let wrapper: VueWrapper | undefined
const REQUEST = { itemId: '3e4f5a6b-7c8d-4e9f-8a1b-2c3d4e5f6071', direction: 'decrease' as const, quantity: '4', reason: 'Contagem CT-0031' }

function signIn(role: Role): void {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@exemplo.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role },
  })
}

async function mountHost(role: Role = 'stockist') {
  signIn(role)
  wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(StockAdjustmentHost)) }, { attachTo: document.body })
  await flushPromises()
}

const dialog = () => document.querySelector<HTMLElement>('[role="dialog"]')

beforeEach(() => setActivePinia(createPinia()))
afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

// Saída, Perda and Ajuste left the app (Inventory 29): the bridge only refuses (Transactions 20 · case 04)
describe('StockAdjustmentHost', () => {
  it('opens the refusal and answers "cancelled" once it is closed', async () => {
    await mountHost()
    expect(isStockAdjustmentAvailable()).toBe(true)

    const answer = requestStockAdjustment(REQUEST)
    await flushPromises()
    expect(dialog()!.textContent).toContain(MANUAL_MOVEMENT_GONE)

    ;[...dialog()!.querySelectorAll<HTMLButtonElement>('button')].find((button) => button.textContent?.trim() === 'Entendi')!.click()
    await expect(answer).resolves.toEqual({ status: 'cancelled' })
  })

  it('opens nothing for the cook, and leaves the bridge when unmounted', async () => {
    await mountHost('cook')

    await expect(requestStockAdjustment(REQUEST)).resolves.toEqual({ status: 'cancelled' })
    expect(dialog()).toBeNull()

    wrapper!.unmount()
    wrapper = undefined
    expect(isStockAdjustmentAvailable()).toBe(false)
  })
})
