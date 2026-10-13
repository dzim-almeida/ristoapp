import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { movement } from '../fixtures'
import type { Movement } from '../types'
import MovementDetailsDrawer from './MovementDetailsDrawer.vue'

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

async function openDrawer(value: Movement) {
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(MovementDetailsDrawer, { open: true, movement: value })) },
    { attachTo: document.body },
  )
  await flushPromises()
  return document.querySelector<HTMLElement>('[role="dialog"]')!
}

describe('MovementDetailsDrawer', () => {
  it('shows a reversal with the code, the date and the link to the original', async () => {
    // Transactions 05 · case 13
    const reversal = movement({
      movement_type: 'reversal',
      quantity: '-15.000',
      total_value: '-1500.00',
      balance_after: '45.500',
      reversal_of: { id: '7a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d', code: 'MV-7A1B2C3D' },
      is_reversible: false,
    })

    const panel = await openDrawer(reversal)

    expect(panel.querySelector('h2')?.textContent).toContain('Detalhes do lançamento')
    const description = document.getElementById(panel.getAttribute('aria-describedby')!)!
    expect(description.textContent).toMatch(/^MV-3F2A9C1B · 13\/10\/2026 \d{2}:\d{2}$/)
    expect(panel.textContent).toContain('Estorno de')
    expect(panel.textContent).toContain('MV-7A1B2C3D')
    expect(panel.textContent).toContain('Saldo depois')
    expect(panel.querySelector('[data-part="balance-after"]')?.textContent).toBe('45,5 kg')
    expect(panel.textContent).toContain('Filé mignon · PROD-0012')
  })

  it('shows "—" when there is no balance after', async () => {
    // Transactions 05 · case 13
    const panel = await openDrawer(movement({ balance_after: null }))

    expect(panel.querySelector('[data-part="balance-after"]')?.textContent).toBe('—')
  })
})
