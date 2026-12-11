import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { GROUPS } from '../test-support/fixtures'
import { signIn, testRouter } from '../test-support/test-utils'
import type { GroupListEntry } from '../types'
import GroupActionsMenu from './GroupActionsMenu.vue'

let wrapper: VueWrapper | undefined
let emitted: unknown[][] = []

beforeEach(() => {
  setActivePinia(createPinia())
  signIn('admin')
  emitted = []
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

async function open(group: GroupListEntry) {
  const router = testRouter()
  await router.push('/contagem/grupos')
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(GroupActionsMenu, { group, onSetStatus: (...args: unknown[]) => emitted.push(args) })) },
    { attachTo: document.body, global: { plugins: [router] } },
  )
  await flushPromises()
  await wrapper.get('button').trigger('keydown', { key: 'Enter' })
  await flushPromises()
  return [...document.querySelectorAll<HTMLElement>('[role="menuitem"]')]
}

describe('GroupActionsMenu', () => {
  it('offers to edit and to inactivate an active group, with the hint', async () => {
    // Stock-Count 08 · case 09
    const items = await open(GROUPS[0]!)

    expect(wrapper!.get('button').attributes('aria-label')).toBe('Ações do grupo Insumos Secos e Grãos')
    expect(items.map((item) => item.querySelector('[data-part="label"]')?.textContent?.trim() ?? item.textContent?.trim())).toEqual([
      'Editar grupo',
      'Inativar grupo',
    ])
    expect(items[1]!.textContent).toContain('Grupos usados em contagens só podem ser inativados.')

    items[1]!.click()
    await flushPromises()
    expect(emitted).toEqual([[GROUPS[0], false]])
  })

  it('offers to reactivate an inactive group', async () => {
    // Stock-Count 08 · case 09
    const items = await open(GROUPS[4]!)

    expect(items.map((item) => item.textContent?.trim())).toEqual(['Editar grupo', 'Reativar grupo'])
    items[1]!.click()
    await flushPromises()
    expect(emitted).toEqual([[GROUPS[4], true]])
  })
})
