import { flushPromises } from '@vue/test-utils'
import { expect, vi } from 'vitest'

/** Picks "Ativo" or "Inativo" in the Situação select of the supplier form (the options render in a portal). */
export async function chooseSituation(label: 'Ativo' | 'Inativo'): Promise<void> {
  // jsdom lacks the APIs the select content calls while positioning and scrolling
  Element.prototype.scrollIntoView ??= vi.fn()
  Element.prototype.hasPointerCapture ??= vi.fn(() => false)
  Element.prototype.releasePointerCapture ??= vi.fn()
  const trigger = document.querySelector<HTMLElement>('[role="combobox"]')!
  trigger.focus()
  trigger.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true }))
  await vi.waitFor(() => expect(document.querySelectorAll('[role="option"]').length).toBeGreaterThan(0))
  const option = [...document.querySelectorAll<HTMLElement>('[role="option"]')].find((each) => each.textContent?.trim() === label)!
  option.focus()
  option.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true }))
  await flushPromises()
}
