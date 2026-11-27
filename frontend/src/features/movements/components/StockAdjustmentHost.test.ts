import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { defineComponent, h } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { isStockAdjustmentAvailable, requestStockAdjustment } from '@/shared/composables/useStockAdjustment'

import StockAdjustmentHost from './StockAdjustmentHost.vue'

// The drawer itself has its own tests (MovementDrawer.test.ts): here only what the host hands it
const DrawerStub = defineComponent({
  name: 'MovementDrawer',
  props: { open: Boolean, preset: { type: Object, default: null } },
  emits: ['update:open', 'created'],
  setup: (_, { slots }) => () => h('div', slots.default?.()),
})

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
  wrapper = mount(StockAdjustmentHost, { global: { stubs: { MovementDrawer: DrawerStub } } })
  await flushPromises()
}

const drawer = () => wrapper!.findComponent(DrawerStub)

beforeEach(() => setActivePinia(createPinia()))
afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
})

describe('StockAdjustmentHost (Stock-Count 14 · case 15)', () => {
  it('opens "Nova Movimentação" filled as an adjustment and answers "created" after the write', async () => {
    await mountHost()
    expect(isStockAdjustmentAvailable()).toBe(true)

    const answer = requestStockAdjustment(REQUEST)
    await flushPromises()
    expect(drawer().props()).toEqual({ open: true, preset: { kind: 'adjustment', ...REQUEST } })

    drawer().vm.$emit('created', {})
    drawer().vm.$emit('update:open', false)
    await expect(answer).resolves.toEqual({ status: 'created' })
  })

  it('answers "cancelled" when the panel closes without a write', async () => {
    await mountHost('admin')

    const answer = requestStockAdjustment(REQUEST)
    await flushPromises()
    drawer().vm.$emit('update:open', false)

    await expect(answer).resolves.toEqual({ status: 'cancelled' })
  })

  it('opens nothing for the cook, and leaves the bridge when unmounted', async () => {
    await mountHost('cook')

    await expect(requestStockAdjustment(REQUEST)).resolves.toEqual({ status: 'cancelled' })
    expect(drawer().exists()).toBe(false)

    wrapper!.unmount()
    wrapper = undefined
    expect(isStockAdjustmentAvailable()).toBe(false)
  })
})
