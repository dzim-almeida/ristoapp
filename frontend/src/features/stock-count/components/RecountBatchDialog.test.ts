import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { RESPONSIBLES, RESULT_ITEMS } from '../test-support/fixtures'
import type { Card } from '../types'
import RecountBatchDialog from './RecountBatchDialog.vue'

let wrapper: VueWrapper | undefined
afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

const CURRENT = { id: RESPONSIBLES[0]!.id, name: RESPONSIBLES[0]!.name }

async function open(items = RESULT_ITEMS.slice(0, 3), handlers: Record<string, (...args: unknown[]) => void> = {}, cards: Card[] = []) {
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(RecountBatchDialog, { open: true, items, current: CURRENT, responsibles: RESPONSIBLES, cards, ...handlers })) },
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

  describe('with cards (Stock-Count 58)', () => {
    const COOK = RESPONSIBLES.find((person) => person.role === 'cook')!
    // The items of RESULT_ITEMS freeze one group each; the cards are those groups with a responsible
    const cards: Card[] = [...new Map(RESULT_ITEMS.slice(0, 3).map((row) => [row.groups[0]!.id, row.groups[0]!])).values()].map((group, index) => ({
      id: group.id,
      name: group.name,
      position: index + 1,
      total: 4,
      counted: 4,
      excluded: 0,
      responsible: { id: RESPONSIBLES[index]!.id, name: RESPONSIBLES[index]!.name },
      submitted_at: '2026-12-21T17:32:00Z',
      submitted_by_name: RESPONSIBLES[index]!.name,
    }))
    const select = () => wrapper!.getComponent(BaseSelect)

    it('explains that the cards of the items go back, with the card of each item in a column', async () => {
      // Stock-Count 58 · case 06
      await open(RESULT_ITEMS.slice(0, 3), {}, cards)
      expect(dialog().textContent).toContain('Os cartões destes itens voltam para medição. Os outros cartões não mudam.')
      expect(dialog().textContent).toContain('você finaliza de novo')
      expect([...dialog().querySelectorAll('th')].map((node) => node.textContent?.trim())).toContain('Cartão')
      const names = [...dialog().querySelectorAll('[data-part="item-card"]')].map((node) => node.textContent)
      expect(names).toEqual(RESULT_ITEMS.slice(0, 3).map((row) => row.groups[0]!.name))
    })

    it('starts on "Manter o responsável de cada cartão" and lists everyone, the cook included', async () => {
      // Stock-Count 58 · case 07
      await open(RESULT_ITEMS.slice(0, 3), {}, cards)
      expect(select().props('modelValue')).toBeNull()
      const options = select().props('options') as { value: string | null; label: string }[]
      expect(options[0]).toEqual({ value: null, label: 'Manter o responsável de cada cartão' })
      expect(options.map((option) => option.label)).toContain(`${COOK.name} (Cozinheiro)`)
      expect(dialog().textContent).toContain('Escolher alguém reatribui os cartões destes itens a essa pessoa.')
    })

    it('confirms without changing anyone: no responsible, no name', async () => {
      // Stock-Count 58 · case 08
      const events: unknown[][] = []
      await open(RESULT_ITEMS.slice(0, 2), { onConfirm: (...args: unknown[]) => events.push(args) }, cards)
      await typeReason('Diferença grande demais.')
      confirmButton().click()
      await flushPromises()
      expect(events).toEqual([['Diferença grande demais.', null, null]])
    })

    it('confirms with a cook, who takes the cards of the items', async () => {
      // Stock-Count 58 · case 09
      const events: unknown[][] = []
      await open(RESULT_ITEMS.slice(0, 2), { onConfirm: (...args: unknown[]) => events.push(args) }, cards)
      select().vm.$emit('update:modelValue', COOK.id)
      await typeReason('Diferença grande demais.')
      confirmButton().click()
      await flushPromises()
      expect(events).toEqual([['Diferença grande demais.', COOK.id, COOK.name]])
    })
  })

  it('keeps the whole count to the current responsible when there are no cards, and never offers the cook (Stock-Count 58 · case 10)', async () => {
    await open()
    expect(dialog().textContent).toContain('A contagem volta para o responsável')
    expect(dialog().textContent).toContain('Trocar o responsável reatribui a contagem inteira.')
    expect(dialog().textContent).not.toContain('Os cartões destes itens')
    expect(dialog().querySelector('[data-part="item-card"]')).toBeNull()
    const select = wrapper!.getComponent(BaseSelect)
    expect(select.props('modelValue')).toBe(CURRENT.id)
    const labels = (select.props('options') as { label: string }[]).map((option) => option.label)
    expect(labels[0]).toBe(`${CURRENT.name} (atual)`)
    expect(labels.some((label) => label.includes('Cozinheiro'))).toBe(false)
  })
})
