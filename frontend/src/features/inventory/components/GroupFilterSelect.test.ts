import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import GroupFilterSelect from './GroupFilterSelect.vue'

const OPTIONS = [
  { id: 'a0000000-0000-4000-8000-000000000001', name: 'Carnes e Aves', itemCount: 42 },
  { id: 'a0000000-0000-4000-8000-000000000002', name: 'Mercearia', itemCount: 1 },
  { id: 'a0000000-0000-4000-8000-000000000003', name: 'Bebidas', itemCount: 0 },
]

let wrapper: VueWrapper | undefined

function mountSelect(modelValue: string[] = [], onUpdate: (value: string[]) => void = () => {}) {
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(GroupFilterSelect, { options: OPTIONS, modelValue, 'onUpdate:modelValue': onUpdate }),
        ),
    },
    { attachTo: document.body },
  )
  return wrapper
}

const trigger = () => wrapper!.get('button[aria-label="Filtrar por grupo"]')
const items = () => [...document.querySelectorAll<HTMLElement>('[role="menuitemcheckbox"]')]

async function open() {
  await trigger().trigger('keydown', { key: 'Enter' })
  await flushPromises()
}

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

describe('GroupFilterSelect', () => {
  it.each([
    [[], 'Todos os grupos'],
    [[OPTIONS[0]!.id], 'Carnes e Aves'],
    [[OPTIONS[0]!.id, OPTIONS[1]!.id], '2 grupos'],
  ])('writes the trigger for %j: %s', (selected, text) => {
    // Inventory 49 · case 13
    mountSelect(selected)

    expect(trigger().text()).toBe(text)
  })

  it('lists "Todos os grupos" and every group with its count, as checkable items', async () => {
    // Inventory 49 · case 14
    mountSelect([OPTIONS[1]!.id])
    await open()

    expect(items().map((item) => item.textContent?.replace(/\s+/g, ' ').trim())).toEqual([
      'Todos os grupos',
      'Carnes e Aves42, 42 insumos',
      'Mercearia1, 1 insumo',
      'Bebidas0, 0 insumos',
    ])
    expect(items().map((item) => item.getAttribute('aria-checked'))).toEqual(['false', 'false', 'true', 'false'])
  })

  it('marks and unmarks groups, keeping the menu open', async () => {
    // Inventory 49 · case 15
    const emitted: string[][] = []
    mountSelect([], (value) => emitted.push(value))
    await open()

    items()[1]!.click()
    await flushPromises()
    expect(emitted.at(-1)).toEqual([OPTIONS[0]!.id])
    expect(document.querySelector('[role="menu"]')).not.toBeNull()
  })

  it('clears with "Todos os grupos" and treats every group marked as no filter', async () => {
    // Inventory 49 · case 15
    const emitted: string[][] = []
    mountSelect([OPTIONS[0]!.id, OPTIONS[1]!.id], (value) => emitted.push(value))
    await open()

    items()[3]!.click()
    await flushPromises()
    expect(emitted.at(-1)).toEqual([])

    items()[0]!.click()
    await flushPromises()
    expect(emitted.at(-1)).toEqual([])
  })
})
