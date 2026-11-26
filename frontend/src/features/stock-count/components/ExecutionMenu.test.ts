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

async function items(isAdmin: boolean, isResponsible: boolean, status: ExecutionStatus = 'in_progress') {
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(ExecutionMenu, { execution: { code: 'CT-0031', status }, isAdmin, isResponsible })) },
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
    expect(await items(true, true, 'completed')).toBeNull()
  })
})
