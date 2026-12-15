import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'

import { ROUTINES } from '../test-support/fixtures'
import { signIn, testRouter } from '../test-support/test-utils'
import type { RoutineListEntry } from '../types'
import RoutineRowMenu from './RoutineRowMenu.vue'

let wrapper: VueWrapper | undefined

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

async function mountMenu(role: Role, routine: RoutineListEntry, withLater = true) {
  signIn(role)
  const router = testRouter(withLater)
  await router.push('/contagem')
  wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(RoutineRowMenu, { routine })) }, {
    attachTo: document.body,
    global: { plugins: [router] },
  })
  await flushPromises()
  return wrapper
}

async function openItems(): Promise<string[]> {
  await wrapper!.get('button').trigger('keydown', { key: 'Enter' })
  await flushPromises()
  return [...document.querySelectorAll('[role="menuitem"]')].map((item) => item.textContent?.trim() ?? '')
}

describe('RoutineRowMenu', () => {
  it('offers the actions of the routine to the admin', async () => {
    // Stock-Count 07 · case 15
    await mountMenu('admin', ROUTINES[0]!)

    expect(wrapper!.get('button').attributes('aria-label')).toBe('Ações da rotina Estoque Semanal Geral')
    expect(await openItems()).toEqual(['Ver detalhes', 'Editar rotina', 'Pausar rotina', 'Cancelar o dia'])
  })

  it('offers "Retomar rotina" for a paused routine', async () => {
    await mountMenu('admin', ROUTINES[4]!)

    expect(await openItems()).toEqual(['Ver detalhes', 'Editar rotina', 'Retomar rotina'])
  })

  it('shows nothing to the stockist', async () => {
    // Stock-Count 07 · case 15
    await mountMenu('stockist', ROUTINES[0]!)

    expect(wrapper!.find('button').exists()).toBe(false)
  })

  it('shows nothing before the routine screens exist', async () => {
    await mountMenu('admin', ROUTINES[0]!, false)

    expect(wrapper!.find('button').exists()).toBe(false)
  })
})
