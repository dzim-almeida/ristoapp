import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'

import { OUTGOING, movement } from '../fixtures'
import type { Movement } from '../types'
import MovementActionsMenu from './MovementActionsMenu.vue'

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

async function menuItems(role: Role, value: Movement): Promise<string[]> {
  setActivePinia(createPinia())
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role, is_owner: false },
  })
  wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(MovementActionsMenu, { movement: value })) }, { attachTo: document.body })
  await wrapper.get('button').trigger('keydown', { key: 'Enter' })
  await flushPromises()
  const items = [...document.querySelectorAll('[role="menuitem"]')].map((item) => item.textContent?.trim() ?? '')
  wrapper.unmount()
  wrapper = undefined
  return items
}

describe('MovementActionsMenu', () => {
  it('offers "Estornar" only to an admin, on a reversible line', async () => {
    // Transactions 07 · case 03
    expect(await menuItems('admin', OUTGOING)).toEqual(['Ver detalhes', 'Estornar'])
    expect(await menuItems('admin', movement({ is_reversible: false, reversed_by: { id: OUTGOING.id, code: OUTGOING.code } }))).toEqual([
      'Ver detalhes',
    ])
    expect(await menuItems('stockist', OUTGOING)).toEqual(['Ver detalhes'])
  })
})
