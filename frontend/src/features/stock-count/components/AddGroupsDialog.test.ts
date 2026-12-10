import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'

import { BaseInput, BaseTooltipProvider } from '@/shared/components'

import { GROUP_OPTIONS } from '../test-support/fixtures'
import { stockCountService } from '../service'
import type { GroupOption } from '../types'
import AddGroupsDialog from './AddGroupsDialog.vue'

const OPTIONS: GroupOption[] = [
  ...GROUP_OPTIONS,
  { id: '3c4d5e6f-7081-4293-a4b5-c6d7e8f9a0b1', name: 'Carnes e Aves', description: 'Cortes bovinos', item_count: 10 },
]
let wrapper: VueWrapper | undefined
let added: GroupOption[][] = []
let created = 0

beforeEach(() => {
  added = []
  created = 0
  vi.spyOn(stockCountService, 'listGroupOptions').mockResolvedValue(OPTIONS)
})

afterEach(() => {
  wrapper?.unmount()
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

async function open() {
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(AddGroupsDialog, {
            open: true,
            existingIds: [GROUP_OPTIONS[0]!.id],
            onAdd: (groups: GroupOption[]) => added.push(groups),
            onCreateGroup: () => (created += 1),
          }),
        ),
    },
    { attachTo: document.body, global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient() }]] } },
  )
  await flushPromises()
  return document.querySelector<HTMLElement>('[role="dialog"]')!
}

const rows = () => [...document.querySelectorAll<HTMLElement>('[data-part="group-option"]')]
const button = (text: string) => [...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === text)

describe('AddGroupsDialog', () => {
  it('searches, marks two and adds them; the ones in the routine are disabled', async () => {
    // Stock-Count 09 · case 10
    const dialog = await open()
    expect(dialog.textContent).toContain('Escolha os grupos ativos que entram na rotina.')

    const present = rows()[0]!
    expect(present.querySelector<HTMLInputElement>('input')!.disabled).toBe(true)
    expect(present.textContent).toContain('Já está na rotina')
    expect(button('Adicionar 0 grupos')!.disabled).toBe(true)

    rows()[2]!.querySelector('input')!.click()
    rows()[1]!.querySelector('input')!.click()
    await flushPromises()
    button('Adicionar 2 grupos')!.click()
    await flushPromises()
    expect(added).toEqual([[OPTIONS[2], OPTIONS[1]]])
  })

  it('filters by name or description in the browser', async () => {
    await open()

    wrapper!.getComponent(BaseInput).vm.$emit('update:modelValue', 'bovinos')
    await flushPromises()

    expect(rows().map((row) => row.textContent)).toEqual([expect.stringContaining('Carnes e Aves')])
  })

  it('asks to create a new group', async () => {
    await open()

    button('Criar novo grupo')!.click()
    expect(created).toBe(1)
  })
})
