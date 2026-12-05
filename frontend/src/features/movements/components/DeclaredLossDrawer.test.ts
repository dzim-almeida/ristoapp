import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'

import { declaredLoss } from '../fixtures'
import type { DeclaredLoss } from '../types'
import DeclaredLossDrawer from './DeclaredLossDrawer.vue'

let wrapper: VueWrapper | undefined

beforeEach(() => setActivePinia(createPinia()))
afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

async function openDrawer(loss: DeclaredLoss, role: Role = 'admin', onEdit = vi.fn()) {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role },
  })
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(DeclaredLossDrawer, { open: true, loss, onEdit })) },
    { attachTo: document.body },
  )
  await flushPromises()
  return document.querySelector<HTMLElement>('[role="dialog"]')!
}

describe('DeclaredLossDrawer (H05 · Transactions 20 · case 17)', () => {
  it('shows the loss, its situation and its value to the admin', async () => {
    const edit = vi.fn()
    const loss = declaredLoss({ estimated_value: '179.80', notes: 'Caiu da bancada', from_device: true })
    const panel = await openDrawer(loss, 'admin', edit)

    expect(panel.textContent).toContain('Filé mignon')
    expect(panel.textContent).toContain('Perda declarada em')
    expect(panel.querySelector('[data-part="situation"]')!.textContent?.trim()).toBe('Em aberto')
    const details = panel.querySelector('[data-part="details"]')!.textContent ?? ''
    for (const text of ['2 kg', 'R$ 179,80', 'Estragou', 'Rafael Souza', 'Aparelho', 'Caiu da bancada']) {
      expect(details).toContain(text)
    }

    ;[...panel.querySelectorAll('button')].find((node) => node.textContent?.trim() === 'Corrigir')!.click()
    await flushPromises()
    expect(edit).toHaveBeenCalledWith(loss)
  })

  it('shows no value to the stockist and no "Corrigir" without can_edit', async () => {
    const panel = await openDrawer(declaredLoss({ can_edit: false }), 'stockist')

    expect(panel.textContent).not.toContain('Valor estimado')
    expect(panel.querySelector('[data-part="value"]')).toBeNull()
    expect([...panel.querySelectorAll('button')].some((node) => node.textContent?.trim() === 'Corrigir')).toBe(false)
  })
})
