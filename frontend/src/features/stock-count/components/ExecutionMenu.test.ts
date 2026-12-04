import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import type { ExecutionStatus } from '../types'
import ExecutionMenu from './ExecutionMenu.vue'

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  document.body.innerHTML = ''
})

async function items(isAdmin: boolean, isResponsible: boolean, status: ExecutionStatus = 'in_progress', extra: Record<string, unknown> = {}) {
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(ExecutionMenu, { execution: { code: 'CT-0031', status, ...extra }, isAdmin, isResponsible })) },
    { attachTo: document.body },
  )
  const trigger = wrapper.find('button')
  if (!trigger.exists()) return null
  await trigger.trigger('keydown', { key: 'Enter' })
  await flushPromises()
  return [...document.querySelectorAll('[role="menuitem"]')].map((item) => item.textContent?.trim())
}

describe('ExecutionMenu', () => {
  it('offers the actions of each role, and nothing once concluded', async () => {
    // Stock-Count 10 · case 25
    expect(await items(true, false)).toEqual(['Assumir ou atribuir', 'Cancelar contagem'])
    wrapper!.unmount()
    document.body.innerHTML = ''
    expect(await items(false, true)).toEqual(['Cancelar contagem'])
    wrapper!.unmount()
    expect(await items(false, false)).toBeNull()
    wrapper!.unmount()
    // Stock-Count 20: a completed count is only for the admin, to correct or to reverse
    expect(await items(false, true, 'completed')).toBeNull()
  })

  it('offers the correction and the reversal of a completed count to the admin, once each', async () => {
    // Stock-Count 20 · case 13
    expect(await items(true, true, 'completed')).toEqual(['Contagem corretiva', 'Estornar contagem'])
    wrapper!.unmount()
    document.body.innerHTML = ''
    expect(await items(true, false, 'completed', { corrected_by: { id: 'x', code: 'CT-0032' } })).toEqual(['Estornar contagem'])
    wrapper!.unmount()
    document.body.innerHTML = ''
    expect(await items(true, false, 'completed', { reversed_at: '2026-11-26T12:00:00Z' })).toEqual(['Contagem corretiva'])
  })
})
