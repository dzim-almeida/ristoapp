import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { RESPONSIBLES, RESULT_ITEMS } from '../test-support/fixtures'
import RecountBatchDialog from './RecountBatchDialog.vue'

let wrapper: VueWrapper | undefined
afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

const CURRENT = { id: RESPONSIBLES[0]!.id, name: RESPONSIBLES[0]!.name }

async function open(items = RESULT_ITEMS.slice(0, 3), handlers: Record<string, (...args: unknown[]) => void> = {}) {
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(RecountBatchDialog, { open: true, items, current: CURRENT, responsibles: RESPONSIBLES, ...handlers })) },
    { attachTo: document.body },
  )
  await flushPromises()
}
const dialog = () => document.querySelector<HTMLElement>('[role="dialog"]')!
const confirmButton = () => [...dialog().querySelectorAll<HTMLButtonElement>('button')].find((node) => node.textContent?.trim().startsWith('Pedir recontagem de'))!
async function typeReason(text: string) {
  const area = dialog().querySelector<HTMLTextAreaElement>('textarea[name="reason"]')!
  area.value = text
  area.dispatchEvent(new Event('input'))
  await flushPromises()
}

describe('RecountBatchDialog', () => {
  it('lists the items that go to the recount, with the stock, the count and the difference (pending item 16)', async () => {
    await open()
    const names = [...dialog().querySelectorAll('[data-part="item-name"]')].map((node) => node.textContent)
    expect(names).toEqual(RESULT_ITEMS.slice(0, 3).map((item) => item.item.name))
    expect(dialog().textContent).toContain('Pedir recontagem de 3 itens')
    expect(dialog().textContent).toContain('Estoque atual')
    expect(dialog().textContent).toContain('Diferença')
  })

  it('asks one reason for all, with at least 10 characters', async () => {
    const events: unknown[][] = []
    await open(RESULT_ITEMS.slice(0, 2), { onConfirm: (...args: unknown[]) => events.push(args) })
    expect(confirmButton().disabled).toBe(true)
    await typeReason('curto')
    expect(confirmButton().disabled).toBe(true)
    await typeReason('Diferença grande demais.')
    confirmButton().click()
    await flushPromises()
    expect(events).toEqual([['Diferença grande demais.', null, CURRENT.name]])
  })

  it('takes an item off the list', async () => {
    const removed: unknown[][] = []
    await open(RESULT_ITEMS.slice(0, 2), { onRemove: (...args: unknown[]) => removed.push(args) })
    dialog().querySelector<HTMLButtonElement>('[data-part="remove-item"]')!.click()
    await flushPromises()
    expect(removed).toEqual([[RESULT_ITEMS[0]!.id]])
  })
})
